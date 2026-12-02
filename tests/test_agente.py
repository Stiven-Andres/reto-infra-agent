"""Tests del loop de decisión con un recuperador falso (no carga modelos)."""

import json
from dataclasses import dataclass

from agente.agente import Agente, generador_plantilla
from ingesta.config import UMBRAL_RELEVANCIA


@dataclass
class FragmentoFalso:
    texto: str
    metadatos: dict
    similitud: float


class RecuperadorFalso:
    def __init__(self, similitud: float):
        self.similitud = similitud
        self.llamadas = 0

    def recuperar(self, pregunta, k=4):
        self.llamadas += 1
        return [FragmentoFalso("CAP: consistencia, disponibilidad y tolerancia a particiones.",
                               {"doc_id": "C6", "titulo": "Infografías CAP", "ubicacion": "infografía 2/3"},
                               self.similitud)]


def agente(similitud=0.8, tmp_path=None):
    rec = RecuperadorFalso(similitud)
    archivo = (tmp_path / "trazas.jsonl") if tmp_path else None
    return Agente(rec, generador_plantilla, archivo), rec


def test_tool_no_consulta_el_corpus():
    a, rec = agente()
    r = a.responder("¿Cuántos minutos al mes permite un SLA de 99,9 %?")
    assert r.traza["tipo_final"] == "tool"
    assert r.traza["herramienta"][0]["resultado"]["downtime_permitido"]["mes"]["minutos"] == 43.8
    assert rec.llamadas == 0


def test_varias_llamadas_a_la_herramienta():
    a, _ = agente()
    r = a.responder("Cuantas horas al año permite un SLA de 99,9% y uno de 99,8?")
    resultados = [c["resultado"]["downtime_permitido"]["anio"]["horas"] for c in r.traza["herramienta"]]
    assert resultados == [8.76, 17.52]
    assert "Cálculo 2 de 2" in r.texto  # ambos resultados llegan al generador


def test_rag_incluye_la_cita_en_el_contexto():
    a, rec = agente(similitud=0.8)
    r = a.responder("¿Qué es el teorema CAP?")
    assert r.traza["tipo_final"] == "rag" and rec.llamadas == 1
    assert "Fuente: Infografías CAP, infografía 2/3" in r.texto


def test_fuera_de_alcance_por_baja_similitud():
    a, _ = agente(similitud=UMBRAL_RELEVANCIA - 0.01)
    r = a.responder("¿Qué película me recomiendas?")
    assert r.traza["clasificacion"]["tipo"] == "rag"
    assert r.traza["tipo_final"] == "fuera_de_alcance"
    assert "correccion" in r.traza
    assert "Fuente:" not in r.texto


def test_direct_no_usa_corpus_ni_herramienta():
    a, rec = agente()
    r = a.responder("Hola")
    assert r.traza["tipo_final"] == "direct" and rec.llamadas == 0 and "herramienta" not in r.traza


def test_error_de_herramienta_llega_al_generador():
    a, _ = agente()
    r = a.responder("¿Cuánta caída permite un SLA de 120 %?")
    assert "error" in r.traza["herramienta"][0]["resultado"]


def test_seguimiento_reutiliza_el_ultimo_calculo():
    """Observado en Telegram: "Y uno de 99,7?" después de un cálculo de caída permitida."""
    a, _ = agente()
    a.responder("¿Cuántas horas al año permite un SLA de 99,9 %?", conversacion="c1")
    for seguimiento in ("Y uno de 99,7?", "Y un SLA de 99,7?"):
        r = a.responder(seguimiento, conversacion="c1")
        assert r.traza["tipo_final"] == "tool"
        assert r.traza["clasificacion"]["regla"] == "tool.seguimiento"
        assert r.traza["herramienta"][0]["resultado"]["downtime_permitido"]["anio"]["horas"] == 26.28


def test_seguimiento_no_cruza_conversaciones():
    a, _ = agente()
    a.responder("¿Cuántas horas al año permite un SLA de 99,9 %?", conversacion="c1")
    assert a.responder("Y uno de 99,7?", conversacion="c2").traza["tipo_final"] != "tool"


def test_seguimiento_requiere_un_calculo_previo():
    a, _ = agente()
    a.responder("¿Qué es el teorema CAP?", conversacion="c1")
    assert a.responder("Y uno de 99,7?", conversacion="c1").traza["tipo_final"] != "tool"


def test_seguimiento_no_aplica_a_mensajes_largos():
    a, _ = agente()
    a.responder("¿Cuántas horas al año permite un SLA de 99,9 %?", conversacion="c1")
    r = a.responder("¿Por qué un sistema con 99,7 de disponibilidad necesita redundancia en varias zonas?", conversacion="c1")
    assert r.traza["tipo_final"] != "tool"


def test_traza_se_guarda_en_jsonl(tmp_path):
    a, _ = agente(tmp_path=tmp_path)
    a.responder("Hola")
    a.responder("¿Qué es el teorema CAP?")
    lineas = (tmp_path / "trazas.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 2
    traza = json.loads(lineas[1])
    for clave in ("id", "fecha_utc", "pregunta", "clasificacion", "tipo_final", "recuperacion", "latencia_ms", "respuesta"):
        assert clave in traza


# ---------------------------------------------------------------- periodo pedido (corrección del 2026-12-01)

from agente.agente import periodos_pedidos, resultado_para_contexto, unidades_pedidas  # noqa: E402


def test_periodos_pedidos():
    assert periodos_pedidos("¿Cuántos minutos al mes permite un SLA de 99,95 %?") == ["mes"]
    assert periodos_pedidos("Cuantas horas al año permite un SLA de 99,9%") == ["anio"]
    assert periodos_pedidos("caída mensual y anual de 99,9 %") == ["mes", "anio"]
    assert periodos_pedidos("¿Cuánto downtime permite un SLA de 99,9 %?") == []
    assert periodos_pedidos("disponibilidad de 99,9 % en diseño") == []  # "disponibilidad" y "diseño" no son "día"


def test_regresion_el_modelo_solo_ve_el_periodo_pedido():
    """Observado en la prueba de despliegue limpio: con los cuatro periodos a la vista, el modelo
    respondió "262,8 min al mes" (la cifra anual) para 99,95 %. Ahora el contexto solo trae el mes."""
    a, _ = agente()
    contextos = []
    a.generar = lambda tipo, pregunta, contexto: contextos.append(contexto) or "ok"
    r = a.responder("¿Cuántos minutos al mes permite un SLA de 99,95 %?")
    assert r.traza["periodos_contexto"] == ["mes"]
    assert '"mes": {"minutos": 21.9' in contextos[0]
    assert "262.8" not in contextos[0] and '"anio"' not in contextos[0]
    # la traza conserva el resultado completo de la calculadora
    assert r.traza["herramienta"][0]["resultado"]["downtime_permitido"]["anio"]["minutos"] == 262.8


def test_sin_periodo_el_modelo_ve_mes_y_anio():
    a, _ = agente()
    contextos = []
    a.generar = lambda tipo, pregunta, contexto: contextos.append(contexto) or "ok"
    r = a.responder("¿Cuánto downtime permite un SLA de 99,9 %?")
    assert r.traza["periodos_contexto"] == ["mes", "anio"]
    assert '"mes"' in contextos[0] and '"anio"' in contextos[0]
    assert '"dia"' not in contextos[0] and '"semana"' not in contextos[0]


def test_seguimiento_conserva_el_periodo_de_la_pregunta_anterior():
    a, _ = agente()
    contextos = []
    a.generar = lambda tipo, pregunta, contexto: contextos.append(contexto) or "ok"
    a.responder("¿Cuántos minutos al mes permite un SLA de 99,5 %?", conversacion="c1")
    r = a.responder("Y uno de 99,9?", conversacion="c1")
    assert r.traza["clasificacion"]["regla"] == "tool.seguimiento"
    assert r.traza["periodos_contexto"] == ["mes"]
    assert '"mes": {"minutos": 43.8' in contextos[1] and '"anio"' not in contextos[1]


def test_filtro_no_toca_otras_operaciones():
    res = {"operacion": "serie", "disponibilidad_pct": 99.39, "downtime_esperado": {"mes": {}, "anio": {}}}
    assert resultado_para_contexto(res, ["mes"]) == {"operacion": "serie", "disponibilidad_pct": 99.39,
                                                     "downtime_esperado": {"mes": {}}}
    assert resultado_para_contexto(res, []) is res


def test_unidades_pedidas():
    assert unidades_pedidas("¿Cuántos minutos al mes permite 99,95 %?") == ["minutos"]
    assert unidades_pedidas("Cuantas horas al año permite 99,9%") == ["horas"]
    assert unidades_pedidas("¿Cuánto downtime permite 99,9 %?") == []


def test_seguimiento_conserva_la_unidad():
    """Observado: en el seguimiento, el modelo etiquetó 0,73 h (valor mensual) como anual."""
    a, _ = agente()
    contextos = []
    a.generar = lambda tipo, pregunta, contexto: contextos.append(contexto) or "ok"
    a.responder("¿Cuántos minutos al mes permite un SLA de 99,5 %?", conversacion="c1")
    r = a.responder("Y uno de 99,9?", conversacion="c1")
    assert r.traza["unidades_contexto"] == ["minutos"]
    assert '"mes": {"minutos": 43.8}' in contextos[1] and "horas" not in contextos[1].split("Resultado:")[1].split("formula")[0]
