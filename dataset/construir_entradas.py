"""Construye la entrada de cada ejemplo del dataset con el pipeline real del agente.

Cada ejemplo lleva exactamente el mensaje que el modelo recibe en producción
(agente.prompt.mensaje_usuario), así lo que aprende en el entrenamiento se aplica igual
en producción:

- rag:            los k fragmentos que recupera el recuperador real (embeddinggemma, k=4).
- sin_respuesta:  pregunta con los fragmentos de la pregunta RAG MENOS parecida a ella
                  (cada contexto se usa una sola vez). Le enseña a decir "No encontré…"
                  en lugar de inventar cuando los fragmentos no responden.
- herramienta:    clasificador real + calculadora real (mismo contexto que en producción).
- directo / fuera_de_alcance: sin contexto.

Salida: data/dataset/entradas.jsonl (una línea por ejemplo).

Uso:
    python -m dataset.construir_entradas
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from agente.agente import contexto_herramienta, contexto_rag
from agente.clasificador import clasificar
from agente.prompt import mensaje_usuario
from herramientas.sla import ejecutar
from ingesta.config import K_RECUPERACION
from rag.recuperador import Recuperador

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "data" / "dataset"


def _vectores(recuperador: Recuperador, textos: list[str]) -> np.ndarray:
    v = np.array(list(recuperador.modelo.embed([recuperador.perfil.consulta(t) for t in textos])), dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def _fragmentos(resultados) -> list[dict]:
    return [{"doc_id": r.metadatos["doc_id"], "titulo": r.metadatos["titulo"], "ubicacion": r.metadatos["ubicacion"],
             "similitud": round(r.similitud, 4)} for r in resultados]


def main() -> int:
    preguntas = json.loads((CARPETA / "preguntas.json").read_text(encoding="utf-8"))
    recuperador = Recuperador()
    ejemplos, problemas = [], []

    # RAG
    contextos_rag = []
    for i, q in enumerate(preguntas["rag"], start=1):
        resultados = recuperador.recuperar(q, k=K_RECUPERACION)
        contexto = contexto_rag(resultados)
        contextos_rag.append((q, resultados, contexto))
        ejemplos.append({"id": f"rag-{i:03d}", "tipo": "rag", "pregunta": q,
                         "mensaje_usuario": mensaje_usuario("rag", q, contexto),
                         "fragmentos": _fragmentos(resultados)})

    # Sin respuesta: contexto de la pregunta RAG menos parecida (sin repetir contextos)
    sim = _vectores(recuperador, preguntas["sin_respuesta"]) @ _vectores(recuperador, preguntas["rag"]).T
    usados: set[int] = set()
    for i, q in enumerate(preguntas["sin_respuesta"], start=1):
        j = next(int(x) for x in np.argsort(sim[i - 1]) if int(x) not in usados)
        usados.add(j)
        q_origen, resultados, contexto = contextos_rag[j]
        ejemplos.append({"id": f"sin_respuesta-{i:03d}", "tipo": "rag", "subtipo": "sin_respuesta", "pregunta": q,
                         "mensaje_usuario": mensaje_usuario("rag", q, contexto),
                         "fragmentos": _fragmentos(resultados), "contexto_de": q_origen,
                         "similitud_entre_preguntas": round(float(sim[i - 1, j]), 3)})

    # Herramienta: clasificador y calculadora reales
    for i, q in enumerate(preguntas["herramienta"], start=1):
        decision = clasificar(q)
        if decision.tipo != "tool":
            problemas.append(f"herramienta-{i:03d} no la clasifica como herramienta ({decision.regla}): {q}")
            continue
        llamadas = [{"operacion": o, "argumentos": a, "resultado": ejecutar(o, a)} for o, a in decision.llamadas]
        ejemplos.append({"id": f"herramienta-{i:03d}", "tipo": "tool", "pregunta": q,
                         "mensaje_usuario": mensaje_usuario("tool", q, contexto_herramienta(llamadas)),
                         "llamadas": llamadas})

    for tipo_json, tipo, prefijo in (("directo", "direct", "directo"), ("fuera_de_alcance", "fuera_de_alcance", "fuera_de_alcance")):
        for i, q in enumerate(preguntas[tipo_json], start=1):
            ejemplos.append({"id": f"{prefijo}-{i:03d}", "tipo": tipo, "pregunta": q,
                             "mensaje_usuario": mensaje_usuario(tipo, q, "")})

    with (CARPETA / "entradas.jsonl").open("w", encoding="utf-8") as f:
        for e in ejemplos:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"{len(ejemplos)} entradas escritas en {CARPETA / 'entradas.jsonl'}")
    for p in problemas:
        print("[PROBLEMA]", p)
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
