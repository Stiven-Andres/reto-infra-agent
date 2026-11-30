"""Tests de la calculadora de disponibilidad y SLA.

Incluyen los valores de las diapositivas del curso (C2, diapositivas 8 y 9) y los de
las preguntas de comparación congeladas (Q06–Q08), además de los casos límite.
"""

import math

import pytest

from herramientas import sla
from herramientas.sla import ErrorEntrada


def cerca(a, b, tol=1e-6):
    return math.isclose(a, b, rel_tol=tol, abs_tol=tol)


# ---------------------------------------------------------------- valores del curso (C2, diapositiva 8)

@pytest.mark.parametrize("sla_pct, horas_anio, minutos_mes", [
    (99, 87.6, 438.0),        # diapositiva: ~87,6 h/año, ~7,3 h/mes
    (99.9, 8.76, 43.8),       # ~8,7 h/año, ~43,8 min/mes
    (99.95, 4.38, 21.9),      # ~4,4 h/año, ~21,9 min/mes
    (99.99, 0.876, 4.38),     # ~52 min/año, ~4,4 min/mes
    (99.999, 0.0876, 0.438),  # ~5,3 min/año, ~26 s/mes
])
def test_tabla_de_nueves_de_la_diapositiva(sla_pct, horas_anio, minutos_mes):
    r = sla.downtime_permitido(sla_pct)["downtime_permitido"]
    assert cerca(r["anio"]["horas"], horas_anio)
    assert cerca(r["mes"]["minutos"], minutos_mes)


def test_sla_compuesto_de_la_diapositiva_9():
    # API Gateway 99,99 % · order-service 99,95 % · RDS 99,90 % · Push 99,50 % -> 99,34 %, ~51 h/año
    r = sla.serie([99.99, 99.95, 99.90, 99.50])
    assert round(r["disponibilidad_pct"], 2) == 99.34
    assert 50 <= r["downtime_esperado"]["anio"]["horas"] <= 58


# ---------------------------------------------------------------- preguntas de comparación (Q06–Q08)

def test_q06_serie():
    r = sla.serie([99.95, 99.9, 99.99])
    assert cerca(r["disponibilidad_pct"], 99.840065)
    assert cerca(r["downtime_esperado"]["anio"]["horas"], 14.0103, tol=1e-4)
    assert cerca(r["downtime_esperado"]["mes"]["minutos"], 70.0515, tol=1e-4)


def test_q07_downtime_permitido():
    r = sla.downtime_permitido(99.95)["downtime_permitido"]
    assert cerca(r["mes"]["minutos"], 21.9)
    assert cerca(r["anio"]["horas"], 4.38)


def test_q08_paralelo():
    r = sla.paralelo([99, 99])
    assert cerca(r["disponibilidad_pct"], 99.99)
    assert cerca(r["downtime_esperado"]["anio"]["horas"], 0.876)


# ---------------------------------------------------------------- propiedades

def test_serie_nunca_supera_al_componente_mas_debil():
    assert sla.serie([99.9, 99.5, 99.99])["disponibilidad_pct"] <= 99.5


def test_paralelo_nunca_es_peor_que_el_mejor_componente():
    assert sla.paralelo([90, 95])["disponibilidad_pct"] >= 95


def test_un_solo_componente_es_identidad():
    assert cerca(sla.serie([99.9])["disponibilidad_pct"], 99.9)
    assert cerca(sla.paralelo([99.9])["disponibilidad_pct"], 99.9)


def test_componente_al_100_no_cambia_la_serie():
    assert cerca(sla.serie([100, 99.9])["disponibilidad_pct"], 99.9)


def test_sla_100_no_permite_caida():
    assert sla.downtime_permitido(100)["downtime_permitido"]["anio"]["minutos"] == 0


# ---------------------------------------------------------------- MTTF / MTTR

def test_mttf_mttr():
    r = sla.desde_mttf_mttr(999, 1)
    assert cerca(r["disponibilidad_pct"], 99.9)


def test_mttr_cero_es_100_por_ciento():
    assert sla.desde_mttf_mttr(500, 0)["disponibilidad_pct"] == 100


@pytest.mark.parametrize("mttf, mttr", [(0, 1), (-5, 1), (100, -1)])
def test_mttf_mttr_invalidos(mttf, mttr):
    with pytest.raises(ErrorEntrada):
        sla.desde_mttf_mttr(mttf, mttr)


# ---------------------------------------------------------------- cumplimiento

def test_cumple_justo_en_el_limite():
    r = sla.cumplimiento(99.9, 43.8, "mes")
    assert r["cumple"] is True
    assert cerca(r["margen_minutos"], 0)


def test_no_cumple_si_se_excede():
    r = sla.cumplimiento(99.9, 50, "mes")
    assert r["cumple"] is False
    assert r["margen_minutos"] < 0


def test_sin_caida_cumple():
    r = sla.cumplimiento(99.99, 0, "anio")
    assert r["cumple"] is True
    assert r["disponibilidad_observada_pct"] == 100


def test_caida_mayor_que_el_periodo():
    with pytest.raises(ErrorEntrada):
        sla.cumplimiento(99.9, 24 * 60 + 1, "dia")


def test_caida_negativa():
    with pytest.raises(ErrorEntrada):
        sla.cumplimiento(99.9, -1, "mes")


def test_periodo_desconocido():
    with pytest.raises(ErrorEntrada):
        sla.cumplimiento(99.9, 10, "trimestre")


# ---------------------------------------------------------------- validación de porcentajes

@pytest.mark.parametrize("valor", [0, -1, 100.0001, 150, float("nan"), float("inf"), "99.9", None, True])
def test_porcentajes_invalidos(valor):
    with pytest.raises(ErrorEntrada):
        sla.serie([valor])


def test_lista_vacia():
    with pytest.raises(ErrorEntrada):
        sla.serie([])


def test_no_es_lista():
    with pytest.raises(ErrorEntrada):
        sla.paralelo(99.9)


def test_demasiados_componentes():
    with pytest.raises(ErrorEntrada):
        sla.serie([99.9] * (sla.MAX_COMPONENTES + 1))


def test_porcentaje_minimo_valido():
    # 0,5 % es un porcentaje válido (no se interpreta como fracción 0,5 = 50 %)
    assert cerca(sla.serie([0.5])["disponibilidad_pct"], 0.5)


# ---------------------------------------------------------------- punto de entrada del agente

def test_ejecutar_ok():
    r = sla.ejecutar("paralelo", {"componentes": [99, 99]})
    assert "error" not in r and cerca(r["disponibilidad_pct"], 99.99)


def test_ejecutar_cumplimiento_usa_periodo_por_defecto():
    r = sla.ejecutar("cumplimiento", {"sla": 99.9, "caida_minutos": 10})
    assert r["entrada"]["periodo"] == "mes"


@pytest.mark.parametrize("operacion, argumentos, fragmento", [
    ("raiz_cuadrada", {}, "desconocida"),
    ("serie", {}, "Faltan"),
    ("serie", {"componentes": [99], "extra": 1}, "no reconocidos"),
    ("serie", {"componentes": [120]}, "entre 0"),
    ("serie", "no es un dict", "objeto"),
])
def test_ejecutar_devuelve_error_sin_lanzar(operacion, argumentos, fragmento):
    r = sla.ejecutar(operacion, argumentos)
    assert "error" in r and fragmento in r["error"]


def test_resultados_son_serializables_a_json():
    import json
    for operacion, argumentos in [
        ("serie", {"componentes": [99.9, 99.5]}),
        ("paralelo", {"componentes": [99, 99]}),
        ("downtime_permitido", {"sla": 99.95}),
        ("desde_mttf_mttr", {"mttf_horas": 500, "mttr_horas": 2}),
        ("cumplimiento", {"sla": 99.9, "caida_minutos": 30, "periodo": "mes"}),
    ]:
        json.dumps(sla.ejecutar(operacion, argumentos), ensure_ascii=False)
