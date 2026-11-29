"""Configuración compartida por la ingesta y la recuperación."""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Modelo de embeddings multilingüe (preguntas en español, corpus en español e inglés).
# Se puede cambiar por variable de entorno para comparar modelos con recall@k.
MODELO_EMBEDDINGS = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
)
CACHE_MODELOS = Path(os.getenv("MODELS_DIR", RAIZ / "models")) / "fastembed"

DIRECTORIO_CHROMA = Path(os.getenv("CHROMA_DIR", RAIZ / "chroma_data"))
COLECCION = "corpus"
