"""Mide recall@k del RAG sobre el conjunto de evaluación (data/eval_questions.json).

Una pregunta es acierto si entre los k primeros fragmentos recuperados hay al menos
uno de sus fuentes esperadas (mismo doc_id y misma ubicación). Además del k
declarado, se reportan k=1 y k=8 como referencia, y la posición del primer acierto.

Uso:
    python -m eval.recall_at_k
Escribe la tabla en eval/results/recall_at_k_<modelo>.md
"""

from __future__ import annotations

import json
from pathlib import Path

import chromadb
from fastembed import TextEmbedding

from ingesta.config import CACHE_MODELOS, COLECCION, DIRECTORIO_CHROMA, MODELO_EMBEDDINGS

RAIZ = Path(__file__).resolve().parent.parent
K_MAX = 8


def main() -> None:
    datos = json.loads((RAIZ / "data" / "eval_questions.json").read_text(encoding="utf-8"))
    k = datos["k"]
    modelo = TextEmbedding(MODELO_EMBEDDINGS, cache_dir=str(CACHE_MODELOS))
    coleccion = chromadb.PersistentClient(path=str(DIRECTORIO_CHROMA)).get_collection(COLECCION)

    filas, posiciones = [], []
    for p in datos["preguntas"]:
        vector = next(iter(modelo.embed([p["pregunta"]]))).tolist()
        r = coleccion.query(query_embeddings=[vector], n_results=K_MAX)
        esperadas = {(f["doc_id"], f["ubicacion"]) for f in p["fuentes"]}
        recuperadas = [(m["doc_id"], m["ubicacion"]) for m in r["metadatas"][0]]
        posicion = next((i for i, x in enumerate(recuperadas, 1) if x in esperadas), None)
        posiciones.append(posicion)
        primero = f"{recuperadas[0][0]} — {recuperadas[0][1]}"
        filas.append((p["id"], p["tema"], posicion, primero))

    def recall(kk: int) -> int:
        return sum(1 for pos in posiciones if pos is not None and pos <= kk)

    n = len(posiciones)
    lineas = [
        f"# Recall@k del RAG",
        "",
        f"- Modelo de embeddings: `{MODELO_EMBEDDINGS}`",
        f"- Fragmentos indexados: {coleccion.count()}",
        f"- Preguntas: {n} · k declarado: **{k}**",
        "",
        "| k | Aciertos | Recall |",
        "|---|---|---|",
    ]
    for kk in sorted({1, k, K_MAX}):
        marca = " (declarado)" if kk == k else ""
        lineas.append(f"| {kk}{marca} | {recall(kk)}/{n} | {recall(kk) / n:.0%} |")
    lineas += ["", "| ID | Tema | Posición del primer acierto | Primer fragmento recuperado |", "|---|---|---|---|"]
    for pid, tema, pos, primero in filas:
        lineas.append(f"| {pid} | {tema} | {pos if pos else f'no está en top {K_MAX}'} | {primero} |")

    salida = RAIZ / "eval" / "results" / f"recall_at_k_{MODELO_EMBEDDINGS.split('/')[-1]}.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))
    print(f"\nGuardado en {salida}")


if __name__ == "__main__":
    main()
