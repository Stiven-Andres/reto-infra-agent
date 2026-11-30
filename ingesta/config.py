"""Configuración compartida por la ingesta y la recuperación."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE_MODELOS = Path(os.getenv("MODELS_DIR", RAIZ / "models")) / "fastembed"
DIRECTORIO_CHROMA = Path(os.getenv("CHROMA_DIR", RAIZ / "chroma_data"))


@dataclass(frozen=True)
class PerfilEmbeddings:
    """Un modelo de embeddings y el formato que exige para consultas y documentos.

    Los prefijos son los que documenta cada modelo (ver la descripción del modelo en
    fastembed). fastembed no los agrega solo, así que se aplican aquí.
    """
    nombre: str        # nombre corto, usado en la colección de Chroma
    modelo: str        # identificador en fastembed / Hugging Face
    prefijo_consulta: str = ""
    formato_documento: str = "{titulo} — {ubicacion}\n{texto}"

    @property
    def coleccion(self) -> str:
        return f"corpus_{self.nombre}"

    def consulta(self, pregunta: str) -> str:
        return self.prefijo_consulta + pregunta

    def documento(self, titulo: str, ubicacion: str, texto: str) -> str:
        return self.formato_documento.format(titulo=titulo, ubicacion=ubicacion, texto=texto)


PERFILES = {
    p.nombre: p
    for p in [
        PerfilEmbeddings("mpnet", "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"),
        PerfilEmbeddings(
            "gemma",
            "google/embeddinggemma-300m",
            prefijo_consulta="task: search result | query: ",
            formato_documento="title: {titulo} — {ubicacion} | text: {texto}",
        ),
        PerfilEmbeddings(
            "qwen3",
            "Qwen/Qwen3-Embedding-0.6B-Q",
            prefijo_consulta="Instruct: Given a question, retrieve passages that answer the question\nQuery:",
        ),
    ]
}

# Perfil activo: gemma (recall@4 = 18/18, ~545 MB; ver README, "Resultados de recuperación").
# Se cambia con la variable de entorno EMBEDDING_PROFILE para comparar modelos.
PERFIL = PERFILES[os.getenv("EMBEDDING_PROFILE", "gemma")]

# Modo de recuperación por defecto del agente: "vector", "bm25" o "hibrido".
MODO_RECUPERACION = os.getenv("RETRIEVAL_MODE", "vector")

# Fragmentos que se recuperan por pregunta (el k declarado en la evaluación).
K_RECUPERACION = int(os.getenv("RETRIEVAL_K", "4"))

# Similitud coseno mínima del mejor fragmento para considerar que el corpus tiene algo relevante.
# Calibrado con eval/calibrar_umbral.py: preguntas del dominio >= 0,442 y fuera de tema <= 0,296;
# se usa el punto medio.
UMBRAL_RELEVANCIA = float(os.getenv("RELEVANCE_THRESHOLD", "0.37"))
