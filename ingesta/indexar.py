"""Construye la base vectorial: extrae, fragmenta, calcula embeddings y guarda en Chroma.

Uso:
    python -m ingesta.indexar
La colección se reconstruye desde cero en cada ejecución para que el índice
siempre corresponda exactamente al corpus actual.
"""

from __future__ import annotations

import time
from collections import Counter

import chromadb
from fastembed import TextEmbedding

from ingesta.config import CACHE_MODELOS, COLECCION, DIRECTORIO_CHROMA, MODELO_EMBEDDINGS
from ingesta.extraer import extraer_corpus
from ingesta.fragmentar import fragmentar

LOTE = 64


def main() -> None:
    inicio = time.time()
    secciones = extraer_corpus()
    fragmentos = fragmentar(secciones)
    print(f"{len(secciones)} secciones -> {len(fragmentos)} fragmentos")

    modelo = TextEmbedding(MODELO_EMBEDDINGS, cache_dir=str(CACHE_MODELOS))
    cliente = chromadb.PersistentClient(path=str(DIRECTORIO_CHROMA))
    if COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECCION)
    coleccion = cliente.create_collection(
        COLECCION,
        metadata={"hnsw:space": "cosine", "modelo_embeddings": MODELO_EMBEDDINGS},
    )

    for i in range(0, len(fragmentos), LOTE):
        lote = fragmentos[i:i + LOTE]
        vectores = [v.tolist() for v in modelo.embed([f.texto_embedding for f in lote])]
        coleccion.add(
            ids=[f.id for f in lote],
            embeddings=vectores,
            documents=[f.texto for f in lote],
            metadatas=[f.metadatos for f in lote],
        )
        print(f"  indexados {min(i + LOTE, len(fragmentos))}/{len(fragmentos)}", end="\r")

    por_doc = Counter(f.metadatos["doc_id"].split("-")[0] for f in fragmentos)
    print(f"\nColección '{COLECCION}' con {coleccion.count()} fragmentos en {DIRECTORIO_CHROMA}")
    print("Fragmentos por fuente:", dict(sorted(por_doc.items())))
    print(f"Tiempo total: {time.time() - inicio:.0f} s")


if __name__ == "__main__":
    main()
