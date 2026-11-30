"""Respuesta ideal para los ejemplos de herramienta, generada a partir del resultado real.

Sigue la regla del prompt de sistema para el TIPO herramienta:
- empieza con el resultado principal y sus unidades,
- explica en una o dos líneas la fórmula con los valores del resultado,
- usa solo números del resultado (aquí se formatean, nunca se recalculan),
- si hay error, explica qué dato corregir,
- no agrega "Fuentes" (la herramienta no es un documento del corpus).
Números con coma decimal, como en las diapositivas del curso.
"""

from __future__ import annotations

import re

from agente.clasificador import normalizar

_PERIODOS = {"dia": "al día", "semana": "a la semana", "mes": "al mes", "anio": "al año"}


def num(valor: float, decimales: int = 4) -> str:
    """99.84006 -> '99,8401'; 21.9 -> '21,9'; 4.0 -> '4'."""
    texto = f"{valor:.{decimales}f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def _pct(valor: float) -> str:
    return f"{num(valor)} %"


def _caida(caida: dict, periodo: str) -> str:
    """Duración legible para un periodo: minutos si es menos de 2 h, si no horas (y minutos)."""
    d = caida[periodo]
    if d["horas"] < 2:
        return f"{num(d['minutos'], 2)} min"
    return f"{num(d['horas'], 2)} h"


def _periodo_pedido(pregunta: str) -> str:
    t = normalizar(pregunta)
    for clave, periodo in (("dia", "dia"), ("diario", "dia"), ("semana", "semana"), ("mes", "mes"), ("ano", "anio"), ("anual", "anio")):
        if re.search(rf"\b{clave}\w*\b", t):
            return periodo
    return "anio"


def _error(llamada: dict) -> str:
    mensaje = llamada["resultado"]["error"]
    return (f"No pude hacer el cálculo: {mensaje[0].lower() + mensaje[1:]}\n\n"
            "Corrige ese dato y vuelve a preguntar.")


def _serie(r: dict) -> str:
    comps = r["entrada"]["componentes_pct"]
    factores = " × ".join(num(c / 100, 6) for c in comps)
    return (f"La disponibilidad compuesta en serie es de **{_pct(r['disponibilidad_pct'])}**.\n\n"
            f"Como todos los componentes son necesarios, se multiplican sus disponibilidades: "
            f"A = {factores} = {num(r['disponibilidad_pct'] / 100, 6)}.\n\n"
            f"Eso equivale a una caída esperada de {_caida(r['downtime_esperado'], 'anio')} al año "
            f"y {_caida(r['downtime_esperado'], 'mes')} al mes.")


def _paralelo(r: dict) -> str:
    comps = r["entrada"]["componentes_pct"]
    factores = " × ".join(f"(1 − {num(c / 100, 6)})" for c in comps)
    return (f"Con redundancia en paralelo, la disponibilidad es de **{_pct(r['disponibilidad_pct'])}**.\n\n"
            f"Como basta con que un componente funcione, A = 1 − {factores} = {num(r['disponibilidad_pct'] / 100, 6)}, "
            f"suponiendo fallos independientes.\n\n"
            f"Eso equivale a una caída esperada de {_caida(r['downtime_esperado'], 'anio')} al año.")


def _downtime(llamadas: list[dict], pregunta: str) -> str:
    periodo = _periodo_pedido(pregunta)
    secundario = "mes" if periodo == "anio" else "anio"
    if len(llamadas) == 1:
        r = llamadas[0]["resultado"]
        sla = r["entrada"]["sla_pct"]
        return (f"Un SLA de {_pct(sla)} permite **{_caida(r['downtime_permitido'], periodo)} de caída {_PERIODOS[periodo]}** "
                f"(y {_caida(r['downtime_permitido'], secundario)} {_PERIODOS[secundario]}).\n\n"
                f"Se calcula como (1 − {num(sla / 100, 6)}) × horas del periodo, con mes = 730 h y año = 8760 h.")
    lineas = [f"Caída permitida {_PERIODOS[periodo]} por cada SLA:"]
    for c in llamadas:
        r = c["resultado"]
        lineas.append(f"- **{_pct(r['entrada']['sla_pct'])}**: {_caida(r['downtime_permitido'], periodo)}")
    lineas.append("\nEn cada caso se calcula como (1 − SLA) × horas del periodo, con mes = 730 h y año = 8760 h.")
    return "\n".join(lineas)


def _mttf(r: dict) -> str:
    e = r["entrada"]
    return (f"La disponibilidad es de **{_pct(r['disponibilidad_pct'])}**.\n\n"
            f"Se calcula como A = MTTF / (MTTF + MTTR) = {num(e['mttf_horas'])} / ({num(e['mttf_horas'])} + {num(e['mttr_horas'])}) "
            f"= {num(r['disponibilidad_pct'] / 100, 6)}.\n\n"
            f"Eso equivale a una caída esperada de {_caida(r['downtime_esperado'], 'anio')} al año.")


def _cumplimiento(r: dict) -> str:
    e = r["entrada"]
    periodo = _PERIODOS[e["periodo"]]
    margen = r["margen_minutos"]
    if r["cumple"]:
        veredicto = f"**Sí se cumple** el SLA de {_pct(e['sla_pct'])}."
        detalle = f"Quedó un margen de {num(margen, 2)} min sin usar."
    else:
        veredicto = f"**No se cumple** el SLA de {_pct(e['sla_pct'])}."
        detalle = f"Se excedió en {num(-margen, 2)} min."
    return (f"{veredicto}\n\n"
            f"Hubo {num(e['caida_minutos'], 2)} min de caída y el SLA permite {num(r['downtime_permitido_minutos'], 2)} min {periodo}, "
            f"así que la disponibilidad observada fue de {_pct(r['disponibilidad_observada_pct'])}. {detalle}")


def respuesta_herramienta(pregunta: str, llamadas: list[dict]) -> str:
    errores = [c for c in llamadas if "error" in c["resultado"]]
    if errores:
        return _error(errores[0])
    operacion = llamadas[0]["operacion"]
    r = llamadas[0]["resultado"]
    if operacion == "serie":
        return _serie(r)
    if operacion == "paralelo":
        return _paralelo(r)
    if operacion == "downtime_permitido":
        return _downtime(llamadas, pregunta)
    if operacion == "desde_mttf_mttr":
        return _mttf(r)
    if operacion == "cumplimiento":
        return _cumplimiento(r)
    raise ValueError(f"operación sin plantilla: {operacion}")
