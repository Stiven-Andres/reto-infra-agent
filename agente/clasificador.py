"""Clasificador por reglas: decide si una pregunta va a la herramienta, al corpus o se responde directo.

Orden de evaluación (la primera regla que aplica gana):

1. TOOL    — la pregunta trae números (porcentajes, horas o minutos) y palabras clave
             de una operación de la calculadora; se extraen los argumentos.
             Va primero para que "Hola, ¿cuánto downtime permite 99,9 %?" no se trate como saludo.
2. DIRECT  — preguntas sobre el propio agente, o un saludo/agradecimiento que NO viene
             acompañado de otra pregunta ("Hola, ¿qué es CAP?" es RAG, no DIRECT).
3. RAG     — todo lo demás. Si el corpus no tiene nada relevante, el loop de decisión
             lo detecta por similitud y responde que está fuera de alcance.

Cada decisión devuelve también la regla que se disparó, para registrarla en las trazas.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# ---------------------------------------------------------------- normalización


def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar palabras clave sin depender de la ortografía."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def _numero(texto: str) -> float:
    """'99,95' o '99.95' -> 99.95"""
    return float(texto.replace(",", "."))


_NUM = r"(\d+(?:[.,]\d+)?)"
_PORCENTAJES = re.compile(_NUM + r"\s*(?:%|por\s*ciento)")
_DECIMAL_SUELTO = re.compile(r"(?<![\d.,])(\d+[.,]\d+)(?![\d.,])(?!\s*(?:%|por\s*ciento|h\b|hrs?\b|horas?\b|min\b|minutos?\b))")
_HORAS = re.compile(_NUM + r"\s*(?:h\b|hrs?\b|horas?\b)")
_MINUTOS = re.compile(_NUM + r"\s*(?:min\b|minutos?\b)")
MAX_LLAMADAS = 5
_KW_SLA = re.compile(r"\b(sla|slo|disponib\w*)\b")


def _porcentajes(t: str) -> list[float]:
    """Porcentajes en el orden en que aparecen.

    Además de los que llevan "%", acepta números decimales sin signo ("99,8") si:
    - la pregunta ya trae al menos un porcentaje explícito ("99,9 % y uno de 99,8"), o
    - la pregunta habla de SLA o disponibilidad ("un SLA de 99,2").
    Un entero suelto ("3 réplicas") nunca se toma como porcentaje.
    (Correcciones de decisiones incorrectas observadas el 2026-11-30 en Telegram y en el VPS.)
    """
    explicitos = [(m.start(), _numero(m.group(1))) for m in _PORCENTAJES.finditer(t)]
    if not explicitos and not _KW_SLA.search(t):
        return []
    sueltos = [(m.start(), _numero(m.group(1))) for m in _DECIMAL_SUELTO.finditer(t)
               if 0 < _numero(m.group(1)) <= 100]
    return [valor for _, valor in sorted(explicitos + sueltos)]

_CANTIDADES = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6}
_REPLICAS = re.compile(r"\b(\d+|dos|tres|cuatro|cinco|seis)\s+(?:replicas|instancias|nodos|servidores|copias|zonas)\b")

# ---------------------------------------------------------------- reglas DIRECT

_SALUDO = re.compile(r"^\s*(hola|buen(os|as)\s+(dias|tardes|noches)|hey|saludos)\b")
_AGRADECIMIENTO = re.compile(r"^\s*(gracias|muchas gracias|ok gracias|perfecto,? gracias)\b")
_META = re.compile(r"\b(que puedes hacer|quien eres|que eres|como funcionas|que sabes hacer|para que sirves|que temas (manejas|conoces|cubres))\b")

# ---------------------------------------------------------------- palabras clave TOOL

_KW_CUMPLIMIENTO = re.compile(r"\b(cumpl\w*|incumpl\w*)\b")
_KW_CAIDA = re.compile(r"\b(caid\w*|downtime|indisponib\w*|fuera de servicio|interrupci\w*)\b")
_KW_MTTF = re.compile(r"\b(mttf|mtbf|mttr|falla cada|tiempo medio (entre|hasta) fall\w*|tarda .{0,20}recuper\w*|recuperarse)\b")
_KW_PARALELO = re.compile(r"\b(paralelo|replica\w*|redundan\w*|basta con que (una|uno)|activo-activo|failover)\b")
_KW_SERIE = re.compile(r"\b(serie|pasa por|compuest\w*|cadena|secuencia|depende de)\b")
_KW_PERMITIDO = re.compile(r"\b(permit\w*|cuant\w* (minutos|horas|tiempo)|cuanto downtime|cuanta caida)\b")


@dataclass
class Decision:
    tipo: str                 # "direct" | "tool" | "rag"
    regla: str                # nombre de la regla que se disparó (va a las trazas)
    # Llamadas a la herramienta: (operación, argumentos). Normalmente una; varias cuando la
    # pregunta pide lo mismo para varios valores ("caída permitida de 99,9 % y de 99,8 %").
    llamadas: list[tuple[str, dict]] = field(default_factory=list)

    @property
    def operacion(self) -> str | None:
        return self.llamadas[0][0] if self.llamadas else None

    @property
    def argumentos(self) -> dict:
        return self.llamadas[0][1] if self.llamadas else {}


def _tool(regla: str, operacion: str, argumentos: dict) -> Decision:
    return Decision("tool", regla, [(operacion, argumentos)])


def _periodo(t: str) -> str:
    for palabra, periodo in (("dia", "dia"), ("semana", "semana"), ("mes", "mes"), ("ano", "anio"), ("anual", "anio")):
        if re.search(rf"\b{palabra}\w*\b", t):
            return periodo
    return "mes"


def _regla_tool(t: str) -> Decision | None:
    porcentajes = _porcentajes(t)
    horas = [_numero(x) for x in _HORAS.findall(t)]
    minutos = [_numero(x) for x in _MINUTOS.findall(t)]

    # Cumplimiento: una meta (%) + una caída observada en minutos u horas
    if _KW_CUMPLIMIENTO.search(t) and porcentajes and (minutos or horas):
        caida = minutos[0] if minutos else horas[0] * 60
        return _tool("tool.cumplimiento", "cumplimiento",
                     {"sla": porcentajes[0], "caida_minutos": caida, "periodo": _periodo(t)})

    # MTTF / MTTR: dos duraciones en horas (la primera es el MTTF, la segunda el MTTR)
    if _KW_MTTF.search(t) and len(horas) >= 2:
        return _tool("tool.mttf_mttr", "desde_mttf_mttr", {"mttf_horas": horas[0], "mttr_horas": horas[1]})

    # Paralelo: réplicas o redundancia; "dos réplicas de 99 %" replica el porcentaje N veces
    if _KW_PARALELO.search(t) and porcentajes:
        componentes = porcentajes
        cantidad = _REPLICAS.search(t)
        if len(porcentajes) == 1 and cantidad:
            n = cantidad.group(1)
            componentes = porcentajes * (int(n) if n.isdigit() else _CANTIDADES[n])
        if len(componentes) >= 2:
            return _tool("tool.paralelo", "paralelo", {"componentes": componentes})

    # Serie: varios componentes que se necesitan todos
    if _KW_SERIE.search(t) and len(porcentajes) >= 2:
        return _tool("tool.serie", "serie", {"componentes": porcentajes})

    # Downtime permitido: la pregunta por cuánta caída permite uno o varios SLA.
    # Con varios SLA (y sin pedir serie ni paralelo) se hace una llamada por cada uno.
    if porcentajes and (_KW_PERMITIDO.search(t) or _KW_CAIDA.search(t)):
        llamadas = [("downtime_permitido", {"sla": p}) for p in porcentajes[:MAX_LLAMADAS]]
        return Decision("tool", "tool.downtime_permitido", llamadas)

    return None


def _es_direct(t: str) -> str | None:
    if _META.search(t):
        return "direct.meta"
    for patron, regla in ((_SALUDO, "direct.saludo"), (_AGRADECIMIENTO, "direct.agradecimiento")):
        m = patron.search(t)
        if m:
            resto = re.sub(r"[^\w\s]", " ", t[m.end():]).split()
            if len(resto) <= 2:  # "hola", "hola a todos", "gracias por todo" -> sin otra pregunta
                return regla
    return None


MAX_PALABRAS_SEGUIMIENTO = 8
_NUMERO_PORCENTAJE = re.compile(r"(?<![\d.,])(\d+(?:[.,]\d+)?)(?![\d.,])")
OPERACIONES_CON_SEGUIMIENTO = {"downtime_permitido"}


def clasificar_seguimiento(pregunta: str, ultima_operacion: str | None) -> Decision | None:
    """Pregunta de seguimiento: "Y uno de 99,7?" justo después de un cálculo.

    Solo aplica si (1) el chat tiene un cálculo previo de una operación de un solo valor
    (caída permitida), (2) el mensaje es corto y (3) trae números entre 0 y 100.
    Entonces se repite esa operación con los números nuevos. Se evalúa únicamente cuando
    las reglas normales no clasificaron el mensaje como herramienta ni como directo.
    """
    if ultima_operacion not in OPERACIONES_CON_SEGUIMIENTO:
        return None
    t = normalizar(pregunta)
    if len(re.sub(r"[^\w\s,.%]", " ", t).split()) > MAX_PALABRAS_SEGUIMIENTO:
        return None
    valores = [v for v in (_numero(x) for x in _NUMERO_PORCENTAJE.findall(t)) if 0 < v <= 100]
    if not valores:
        return None
    return Decision("tool", "tool.seguimiento", [(ultima_operacion, {"sla": v}) for v in valores[:MAX_LLAMADAS]])


def clasificar(pregunta: str) -> Decision:
    t = normalizar(pregunta)
    decision = _regla_tool(t)
    if decision:
        return decision
    regla = _es_direct(t)
    if regla:
        return Decision("direct", regla)
    return Decision("rag", "rag.por_defecto")
