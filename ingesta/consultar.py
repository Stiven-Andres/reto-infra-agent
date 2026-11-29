"""Consulta de prueba sobre la base vectorial.

Uso:
    python -m ingesta.consultar "¿Qué es el SLA compuesto?" [-k 4]
"""

from __future__ import annotations

import argparse

import chromadb
from fastembed import TextEmbedding

from ingesta.config import CACHE_MODELOS, COLECCION, DIRECTORIO_CHROMA, MODELO_EMBEDDINGS


def recuperar(pregunta: str, k: int = 4) -> list[dict]:
    modelo = TextEmbedding(MODELO_EMBEDDINGS, cache_dir=str(CACHE_MODELOS))
    coleccion = chromadb.PersistentClient(path=str(DIRECTORIO_CHROMA)).get_collection(COLECCION)
    vector = next(iter(modelo.embed([pregunta]))).tolist()
    r = coleccion.query(query_embeddings=[vector], n_results=k)
    return [
        {"texto": doc, "distancia": dist, **meta}
        for doc, dist, meta in zip(r["documents"][0], r["distances"][0], r["metadatas"][0])
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pregunta")
    parser.add_argument("-k", type=int, default=4)
    args = parser.parse_args()
    for i, f in enumerate(recuperar(args.pregunta, args.k), start=1):
        print(f"[{i}] {f['doc_id']} — {f['ubicacion']}  (distancia {f['distancia']:.3f})")
        print("    " + f["texto"][:300].replace("\n", " ") + "\n")


if __name__ == "__main__":
    main()
