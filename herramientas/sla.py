"""Calculadora de disponibilidad y SLA: la herramienta propia del agente.

Todas las disponibilidades se reciben en PORCENTAJE (0 < x ≤ 100), tal como las
escribe el usuario ("99,95 %" -> 99.95). Así no hay ambigüedad entre 1 % y 100 %.

Convención de periodos, la misma de las diapositivas del curso (C2, diapositiva 8):
año = 8760 h y mes = 730 h (= 8760 / 12). Con ella, 99,9 % -> 8,76 h/año y 43,8 min/mes.

Operaciones:
- serie:                A = A1 · A2 · … · An        (todos los componentes son necesarios)
- paralelo:             A = 1 − (1−A1)(1−A2)…(1−An) (basta con que uno funcione; fallos independientes)
- downtime_permitido:   caída = (1 − SLA) · horas del periodo
- desde_mttf_mttr:      A = MTTF / (MTTF + MTTR)
- cumplimiento:         A observada = 1 − caída / duración del periodo; se compara con el SLA

Cada operación devuelve un diccionario serializable a JSON con la entrada, el resultado
y la fórmula aplicada, para que el modelo generador pueda explicar el cálculo.
Las entradas inválidas lanzan ErrorEntrada con un mensaje en español.
"""

from __future__ import annotations

import math

HORAS_POR_PERIODO = {"dia": 24, "semana": 168, "mes": 730, "anio": 8760}
MAX_COMPONENTES = 50


class ErrorEntrada(ValueError):
    """Entrada inválida para la calculadora (el mensaje se puede mostrar al usuario)."""


# ---------------------------------------------------------------- validaciones

def _numero(valor, nombre: str) -> float:
    # bool es subclase de int en Python: True no debe aceptarse como 1
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErrorEntrada(f"{nombre} debe ser un número, se recibió {valor!r}.")
    if not math.isfinite(valor):
        raise ErrorEntrada(f"{nombre} debe ser un número finito, se recibió {valor!r}.")
    return float(valor)


def _porcentaje(valor, nombre: str = "La disponibilidad") -> float:
    """Valida un porcentaje en (0, 100] y lo devuelve como fracción en (0, 1]."""
    p = _numero(valor, nombre)
    if not 0 < p <= 100:
        raise ErrorEntrada(f"{nombre} debe estar entre 0 (excluido) y 100 %, se recibió {p}.")
    return p / 100


def _componentes(valores) -> list[float]:
    if not isinstance(valores, (list, tuple)) or len(valores) == 0:
        raise ErrorEntrada("Se necesita una lista con al menos un componente.")
    if len(valores) > MAX_COMPONENTES:
        raise ErrorEntrada(f"Se admiten como máximo {MAX_COMPONENTES} componentes.")
    return [_porcentaje(v, f"La disponibilidad del componente {i}") for i, v in enumerate(valores, start=1)]


def _periodo(periodo) -> str:
    if periodo not in HORAS_POR_PERIODO:
        raise ErrorEntrada(f"Periodo desconocido {periodo!r}; use uno de: {', '.join(HORAS_POR_PERIODO)}.")
    return periodo


# ---------------------------------------------------------------- formato de salida

def _downtime_por_periodo(indisponibilidad: float) -> dict:
    """Caída esperada (fracción de indisponibilidad × duración) en minutos y horas por periodo."""
    return {
        periodo: {"minutos": _redondear(indisponibilidad * horas * 60), "horas": _redondear(indisponibilidad * horas)}
        for periodo, horas in HORAS_POR_PERIODO.items()
    }


def _pct(fraccion: float) -> float:
    return round(fraccion * 100, 6)


def _redondear(valor: float) -> float:
    """4 decimales: evita mostrar artefactos de punto flotante como 43.79999999999518."""
    return round(valor, 4)


# ---------------------------------------------------------------- operaciones

def serie(componentes: list[float]) -> dict:
    fracciones = _componentes(componentes)
    a = math.prod(fracciones)
    return {
        "operacion": "serie",
        "entrada": {"componentes_pct": list(componentes)},
        "disponibilidad_pct": _pct(a),
        "downtime_esperado": _downtime_por_periodo(1 - a),
        "formula": "A = " + " × ".join(f"{f:.6g}" for f in fracciones) + f" = {a:.6g}",
    }


def paralelo(componentes: list[float]) -> dict:
    fracciones = _componentes(componentes)
    indisponibilidad = math.prod(1 - f for f in fracciones)
    a = 1 - indisponibilidad
    return {
        "operacion": "paralelo",
        "entrada": {"componentes_pct": list(componentes)},
        "disponibilidad_pct": _pct(a),
        "downtime_esperado": _downtime_por_periodo(indisponibilidad),
        "formula": "A = 1 − " + " × ".join(f"(1 − {f:.6g})" for f in fracciones) + f" = {a:.6g}",
        "supuesto": "Fallos independientes y basta con que un componente funcione.",
    }


def downtime_permitido(sla: float) -> dict:
    a = _porcentaje(sla, "El SLA")
    return {
        "operacion": "downtime_permitido",
        "entrada": {"sla_pct": sla},
        "downtime_permitido": _downtime_por_periodo(1 - a),
        "formula": f"caída = (1 − {a:.6g}) × horas del periodo (mes = 730 h, año = 8760 h)",
    }


def desde_mttf_mttr(mttf_horas: float, mttr_horas: float) -> dict:
    mttf = _numero(mttf_horas, "El MTTF")
    mttr = _numero(mttr_horas, "El MTTR")
    if mttf <= 0:
        raise ErrorEntrada(f"El MTTF debe ser mayor que 0 horas, se recibió {mttf}.")
    if mttr < 0:
        raise ErrorEntrada(f"El MTTR no puede ser negativo, se recibió {mttr}.")
    a = mttf / (mttf + mttr)
    return {
        "operacion": "desde_mttf_mttr",
        "entrada": {"mttf_horas": mttf_horas, "mttr_horas": mttr_horas},
        "disponibilidad_pct": _pct(a),
        "downtime_esperado": _downtime_por_periodo(1 - a),
        "formula": f"A = MTTF / (MTTF + MTTR) = {mttf:g} / ({mttf:g} + {mttr:g}) = {a:.6g}",
    }


def cumplimiento(sla: float, caida_minutos: float, periodo: str = "mes") -> dict:
    meta = _porcentaje(sla, "El SLA")
    caida = _numero(caida_minutos, "La caída observada")
    periodo = _periodo(periodo)
    duracion_min = HORAS_POR_PERIODO[periodo] * 60
    if caida < 0:
        raise ErrorEntrada(f"La caída observada no puede ser negativa, se recibió {caida}.")
    if caida > duracion_min:
        raise ErrorEntrada(f"La caída ({caida:g} min) supera la duración del periodo '{periodo}' ({duracion_min:g} min).")
    observada = 1 - caida / duracion_min
    permitido_min = (1 - meta) * duracion_min
    # Se compara en minutos con una tolerancia mínima: en punto flotante 99,9/100 no es
    # exactamente 0,999, y sin tolerancia una caída justo en el límite daría "no cumple".
    cumple = caida <= permitido_min + 1e-9
    return {
        "operacion": "cumplimiento",
        "entrada": {"sla_pct": sla, "caida_minutos": caida_minutos, "periodo": periodo},
        "disponibilidad_observada_pct": _pct(observada),
        "downtime_permitido_minutos": _redondear(permitido_min),
        "cumple": cumple,
        "margen_minutos": _redondear(permitido_min - caida),  # negativo = se excedió
        "formula": f"A observada = 1 − {caida:g} / {duracion_min:g} = {observada:.6g}; meta = {meta:.6g}",
    }


# ---------------------------------------------------------------- punto de entrada para el agente

OPERACIONES = {
    "serie": (serie, {"componentes"}),
    "paralelo": (paralelo, {"componentes"}),
    "downtime_permitido": (downtime_permitido, {"sla"}),
    "desde_mttf_mttr": (desde_mttf_mttr, {"mttf_horas", "mttr_horas"}),
    "cumplimiento": (cumplimiento, {"sla", "caida_minutos", "periodo"}),
}
OBLIGATORIOS = {"cumplimiento": {"sla", "caida_minutos"}}


def ejecutar(operacion: str, argumentos: dict) -> dict:
    """Ejecuta una operación por nombre. Nunca lanza: devuelve {'error': ...} si algo es inválido.

    Es lo que llama el agente con la operación y los argumentos que extrajo el clasificador.
    """
    try:
        if operacion not in OPERACIONES:
            raise ErrorEntrada(f"Operación desconocida {operacion!r}; use una de: {', '.join(OPERACIONES)}.")
        if not isinstance(argumentos, dict):
            raise ErrorEntrada("Los argumentos deben ser un objeto con nombre y valor.")
        funcion, permitidos = OPERACIONES[operacion]
        sobrantes = set(argumentos) - permitidos
        faltantes = OBLIGATORIOS.get(operacion, permitidos) - set(argumentos)
        if sobrantes:
            raise ErrorEntrada(f"Argumentos no reconocidos para '{operacion}': {', '.join(sorted(sobrantes))}.")
        if faltantes:
            raise ErrorEntrada(f"Faltan argumentos para '{operacion}': {', '.join(sorted(faltantes))}.")
        return funcion(**argumentos)
    except ErrorEntrada as error:
        return {"operacion": operacion, "error": str(error)}
