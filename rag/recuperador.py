"""Recuperación de fragmentos del corpus: vectorial, BM25 o híbrida.

Modo híbrido: se obtienen dos rankings (embeddings y BM25) y se combinan con
Reciprocal Rank Fusion (RRF):

    RRF(d) = Σ_rankings  1 / (K + posición(d))

RRF solo usa posiciones, no puntajes, así que no hay que normalizar escalas
distintas (distancia coseno vs puntaje BM25). K = 60 es el valor estándar del
artículo original de RRF (Cormack et al., 2009); amortigua el peso de las
primeras posiciones.

Búsqueda vectorial exacta: con ~2.000 fragmentos se calcula la similitud coseno
contra todos (una multiplicación de matrices de ~6 MB) en lugar de usar el índice
aproximado HNSW de Chroma, que en las pruebas devolvió resultados distintos entre
ejecuciones. Así la evaluación es reproducible. Chroma se usa como almacenamiento
persistente de vectores, textos y metadatos de cita.
"""

from __future__ import annotations

from dataclasses import dataclass

import chromadb
import numpy as np
from fastembed import TextEmbedding

from ingesta.config import CACHE_MODELOS, DIRECTORIO_CHROMA, MODO_RECUPERACION, PERFIL, PerfilEmbeddings
from rag.bm25 import BM25

K_RRF = 60
CANDIDATOS = 20  # posiciones que aporta cada ranking a la fusión


@dataclass
class Resultado:
    id: str
    texto: str
    metadatos: dict
    puntaje: float                  # puntaje RRF (ordena los resultados)
    similitud: float | None = None  # coseno con la pregunta (None si el fragmento solo vino de BM25)

    @property
    def cita(self) -> str:
        return f"{self.metadatos['titulo']}, {self.metadatos['ubicacion']}"


class Recuperador:
    def __init__(self, perfil: PerfilEmbeddings = PERFIL):
        self.perfil = perfil
        self.modelo = TextEmbedding(perfil.modelo, cache_dir=str(CACHE_MODELOS))
        self.coleccion = chromadb.PersistentClient(path=str(DIRECTORIO_CHROMA)).get_collection(perfil.coleccion)
        todo = self.coleccion.get(include=["documents", "metadatas", "embeddings"])
        self.ids, self.textos, self.metas = todo["ids"], todo["documents"], todo["metadatas"]
        vectores = np.asarray(todo["embeddings"], dtype=np.float32)
        self.vectores = vectores / np.linalg.norm(vectores, axis=1, keepdims=True)
        self.posicion = {i: n for n, i in enumerate(self.ids)}
        # BM25 indexa también el título y la ubicación (p. ej. el nombre de la sección)
        self.bm25 = BM25([f"{m['titulo']} {m['ubicacion']} {t}" for t, m in zip(self.textos, self.metas)])

    def _similitudes(self, pregunta: str) -> np.ndarray:
        consulta = np.asarray(next(iter(self.modelo.embed([self.perfil.consulta(pregunta)]))), dtype=np.float32)
        return self.vectores @ (consulta / np.linalg.norm(consulta))  # coseno exacto contra todos

    def _vectorial(self, similitud: np.ndarray, n: int) -> list[str]:
        return [self.ids[i] for i in np.argsort(-similitud, kind="stable")[:n]]

    def _palabras_clave(self, pregunta: str, n: int) -> list[str]:
        return [self.ids[i] for i in self.bm25.buscar(pregunta, n)]

    def recuperar(self, pregunta: str, k: int = 4, modo: str = MODO_RECUPERACION) -> list[Resultado]:
        if modo not in ("vector", "bm25", "hibrido"):
            raise ValueError(f"modo desconocido: {modo}")
        similitud = self._similitudes(pregunta)
        if modo == "vector":
            rankings = [self._vectorial(similitud, k)]
        elif modo == "bm25":
            rankings = [self._palabras_clave(pregunta, k)]
        else:
            rankings = [self._vectorial(similitud, CANDIDATOS), self._palabras_clave(pregunta, CANDIDATOS)]

        puntaje: dict[str, float] = {}
        for ranking in rankings:
            for posicion, id_ in enumerate(ranking, start=1):
                puntaje[id_] = puntaje.get(id_, 0.0) + 1 / (K_RRF + posicion)
        mejores = sorted(puntaje, key=puntaje.get, reverse=True)[:k]
        return [
            Resultado(i, self.textos[self.posicion[i]], self.metas[self.posicion[i]], puntaje[i],
                      float(similitud[self.posicion[i]]))
            for i in mejores
        ]
