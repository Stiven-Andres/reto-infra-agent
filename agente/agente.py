"""Loop de decisión del agente: clasificar -> actuar -> generar -> registrar la traza.

    pregunta
       │
       ▼
    clasificar()  ── tool ──► herramientas.sla.ejecutar()  ──┐
       │                                                     │
       ├── rag ──► recuperar k fragmentos ──┬─ relevantes ───┤
       │                                    └─ similitud < umbral ─► fuera de alcance (direct)
       │                                                     │
       └── direct ───────────────────────────────────────────┤
                                                             ▼
                                         generar(tipo, pregunta, contexto)
                                                             │
                                                             ▼
                                          traza en JSONL + respuesta al usuario

El generador se inyecta: en producción es el modelo servido por Ollama; en los tests
es una plantilla determinista. Así el loop se prueba sin depender del modelo.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Protocol

from agente.clasificador import clasificar, clasificar_seguimiento, normalizar
from herramientas.sla import ejecutar
from ingesta.config import K_RECUPERACION, RAIZ, UMBRAL_RELEVANCIA

ARCHIVO_TRAZAS = RAIZ / "trazas" / "trazas.jsonl"


class Recuperador(Protocol):
    def recuperar(self, pregunta: str, k: int = ...) -> list: ...


# generar(tipo, pregunta, contexto) -> texto de la respuesta
Generador = Callable[[str, str, str], str]


@dataclass
class Respuesta:
    texto: str
    traza: dict


# ---------------------------------------------------------------- contexto para el generador

def contexto_rag(resultados: list) -> str:
    """Fragmentos numerados con su cita; es exactamente lo que verá el modelo generador."""
    bloques = []
    for i, r in enumerate(resultados, start=1):
        m = r.metadatos
        bloques.append(f"[{i}] Fuente: {m['titulo']}, {m['ubicacion']}\n{r.texto}")
    return "\n\n".join(bloques)


def contexto_herramienta(llamadas: list[dict]) -> str:
    """Una o varias ejecuciones de la calculadora, cada una con su operación, argumentos y resultado."""
    bloques = ["Herramienta: calculadora de disponibilidad y SLA"]
    for i, c in enumerate(llamadas, start=1):
        encabezado = f"Cálculo {i} de {len(llamadas)}\n" if len(llamadas) > 1 else ""
        bloques.append(
            f"{encabezado}Operación: {c['operacion']}\n"
            f"Argumentos: {json.dumps(c['argumentos'], ensure_ascii=False)}\n"
            f"Resultado: {json.dumps(c['resultado'], ensure_ascii=False)}"
        )
    return "\n\n".join(bloques)


# ---------------------------------------------------------------- periodo pedido

# Palabras que nombran un periodo, ya normalizadas (minúsculas y sin tildes: "año" -> "ano").
_PALABRAS_PERIODO = {
    "dia": "dia", "dias": "dia", "diario": "dia", "diaria": "dia", "diarios": "dia", "diarias": "dia",
    "semana": "semana", "semanas": "semana", "semanal": "semana", "semanales": "semana",
    "mes": "mes", "meses": "mes", "mensual": "mes", "mensuales": "mes",
    "ano": "anio", "anos": "anio", "anual": "anio", "anuales": "anio",
}
_ORDEN_PERIODOS = ["dia", "semana", "mes", "anio"]
# Si la pregunta no nombra periodo, se muestran mes y año (como se suelen expresar los SLA): con los
# cuatro periodos a la vista, el modelo dio "0,1 h al mes" para 99,9 % (son 0,73 h).
PERIODOS_POR_DEFECTO = ["mes", "anio"]
_PALABRAS_UNIDAD = {"minuto": "minutos", "minutos": "minutos", "min": "minutos",
                    "hora": "horas", "horas": "horas", "h": "horas"}
# Claves del resultado de la calculadora que traen la caída en los cuatro periodos
_CLAVES_POR_PERIODO = ("downtime_permitido", "downtime_esperado")


def periodos_pedidos(pregunta: str) -> list[str]:
    """Periodos que nombra la pregunta ("al mes", "anual"...), en orden día → año; [] si no nombra ninguno."""
    palabras = set(re.findall(r"[a-z]+", normalizar(pregunta)))
    encontrados = {_PALABRAS_PERIODO[p] for p in palabras if p in _PALABRAS_PERIODO}
    return [p for p in _ORDEN_PERIODOS if p in encontrados]


def unidades_pedidas(pregunta: str) -> list[str]:
    """Unidades que nombra la pregunta ("minutos", "horas"); [] si no nombra ninguna."""
    palabras = set(re.findall(r"[a-z]+", normalizar(pregunta)))
    encontradas = {_PALABRAS_UNIDAD[p] for p in palabras if p in _PALABRAS_UNIDAD}
    return [u for u in ("minutos", "horas") if u in encontradas]


def resultado_para_contexto(resultado: dict, periodos: list[str], unidades: list[str] | None = None) -> dict:
    """Deja en la caída por periodo solo los periodos (y las unidades) pedidos.

    Corrección observada en producción: con los cuatro periodos a la vista, el modelo de 1.7B a veces
    presenta la cifra anual como mensual (99,95 % → "262,8 min al mes", cuando son 21,9). Si la
    pregunta nombra un periodo, el modelo solo ve ese. Si no nombra ninguno, ve mes y año.
    Lo mismo con la unidad: con minutos y horas a la vista, el modelo llegó a etiquetar 0,73 h
    (valor mensual) como anual. Si la pregunta pide minutos u horas, solo ve esa unidad.
    """
    if not periodos and not unidades:
        return resultado
    filtrado = dict(resultado)
    for clave in _CLAVES_POR_PERIODO:
        if isinstance(resultado.get(clave), dict):
            filtrado[clave] = {
                p: ({u: x for u, x in v.items() if u in unidades} if unidades and isinstance(v, dict) else v)
                for p, v in resultado[clave].items() if not periodos or p in periodos
            }
    return filtrado


# ---------------------------------------------------------------- loop

class Agente:
    def __init__(self, recuperador: Recuperador, generar: Generador, archivo_trazas: Path | None = ARCHIVO_TRAZAS):
        self.recuperador = recuperador
        self.generar = generar
        self.archivo_trazas = archivo_trazas
        # Memoria mínima: la última operación de herramienta de cada conversación, solo en RAM
        # (se pierde al reiniciar). Sirve para preguntas de seguimiento como "Y uno de 99,7?".
        self.ultima_operacion: dict[str, str] = {}
        # Periodos y unidades del último cálculo, para que "Y uno de 99,9?" responda igual.
        self.ultimos_periodos: dict[str, tuple[list[str], list[str]]] = {}

    def responder(self, pregunta: str, conversacion: str = "local") -> Respuesta:
        inicio = time.perf_counter()
        traza: dict = {
            "id": uuid.uuid4().hex[:12],
            "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "conversacion": conversacion,
            "modelo": getattr(self.generar, "modelo", "plantilla"),  # qué modelo generó la respuesta
            "pregunta": pregunta,
            "latencia_ms": {},
        }

        # 1. Clasificar (si las reglas mandan a RAG, se revisa si es un seguimiento del último cálculo)
        decision = clasificar(pregunta)
        if decision.tipo == "rag":
            decision = clasificar_seguimiento(pregunta, self.ultima_operacion.get(conversacion)) or decision
        if decision.tipo == "tool":
            self.ultima_operacion[conversacion] = decision.operacion
        else:
            self.ultima_operacion.pop(conversacion, None)
        traza["clasificacion"] = {"tipo": decision.tipo, "regla": decision.regla,
                                  "llamadas": [{"operacion": o, "argumentos": a} for o, a in decision.llamadas]}
        tipo, contexto = decision.tipo, ""

        # 2. Actuar según el tipo
        t = time.perf_counter()
        if tipo == "tool":
            # Una ejecución de la calculadora por cada llamada que extrajo el clasificador
            llamadas = [{"operacion": o, "argumentos": a, "resultado": ejecutar(o, a)} for o, a in decision.llamadas]
            traza["herramienta"] = llamadas  # resultado completo
            # El generador solo ve los periodos pedidos (en un seguimiento, los de la pregunta anterior)
            periodos, unidades = periodos_pedidos(pregunta), unidades_pedidas(pregunta)
            if decision.regla == "tool.seguimiento":
                periodos_ant, unidades_ant = self.ultimos_periodos.get(conversacion, ([], []))
                periodos, unidades = periodos or periodos_ant, unidades or unidades_ant
            self.ultimos_periodos[conversacion] = (periodos, unidades)
            periodos = periodos or PERIODOS_POR_DEFECTO
            traza["periodos_contexto"] = periodos
            traza["unidades_contexto"] = unidades or "todas"
            contexto = contexto_herramienta([{**c, "resultado": resultado_para_contexto(c["resultado"], periodos, unidades)}
                                             for c in llamadas])
            traza["latencia_ms"]["herramienta"] = _ms(t)

        elif tipo == "rag":
            resultados = self.recuperador.recuperar(pregunta, k=K_RECUPERACION)
            traza["recuperacion"] = [
                {"doc_id": r.metadatos["doc_id"], "ubicacion": r.metadatos["ubicacion"],
                 "similitud": round(r.similitud, 4) if r.similitud is not None else None}
                for r in resultados
            ]
            traza["latencia_ms"]["recuperacion"] = _ms(t)
            mejor = max((r.similitud or 0.0) for r in resultados) if resultados else 0.0
            if mejor < UMBRAL_RELEVANCIA:
                # El corpus no tiene nada relevante: se responde como fuera de alcance, sin citar.
                tipo = "fuera_de_alcance"
                traza["correccion"] = {"motivo": f"similitud máxima {mejor:.3f} < umbral {UMBRAL_RELEVANCIA}",
                                       "tipo_final": tipo}
            else:
                contexto = contexto_rag(resultados)

        traza["tipo_final"] = tipo

        # 3. Generar la respuesta
        t = time.perf_counter()
        texto = self.generar(tipo, pregunta, contexto)
        traza["latencia_ms"]["generacion"] = _ms(t)
        traza["latencia_ms"]["total"] = _ms(inicio)
        traza["respuesta"] = texto

        # 4. Registrar la traza
        self._guardar(traza)
        return Respuesta(texto, traza)

    def _guardar(self, traza: dict) -> None:
        if self.archivo_trazas is None:
            return
        self.archivo_trazas.parent.mkdir(parents=True, exist_ok=True)
        with self.archivo_trazas.open("a", encoding="utf-8") as f:
            f.write(json.dumps(traza, ensure_ascii=False) + "\n")


def _ms(desde: float) -> int:
    return round((time.perf_counter() - desde) * 1000)


# ---------------------------------------------------------------- generador de plantilla (sin LLM)

def generador_plantilla(tipo: str, pregunta: str, contexto: str) -> str:
    """Respuesta determinista sin modelo: sirve para tests y para probar el loop de punta a punta."""
    if tipo == "fuera_de_alcance":
        return ("Esa pregunta está fuera de mi especialidad. Puedo ayudarte con temas de Infraestructura de TI "
                "(sistemas distribuidos, disponibilidad, seguridad, documentación) y con cálculos de SLA.")
    if tipo == "direct":
        return ("Soy un asistente de Infraestructura de TI. Respondo preguntas citando el material del curso y "
                "fuentes técnicas, y calculo disponibilidad y SLA (serie, paralelo, downtime permitido, MTTF/MTTR, cumplimiento).")
    return f"[{tipo}] Contexto disponible para el generador:\n{contexto}"
