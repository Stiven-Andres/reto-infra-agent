"""BM25: búsqueda por palabras clave, implementada a mano para poder explicarla.

Puntaje de un documento d para una consulta q:

    BM25(d, q) = Σ_t∈q  IDF(t) · f(t,d)·(k1+1) / ( f(t,d) + k1·(1 − b + b·|d|/avgdl) )

- f(t,d): veces que el término t aparece en d.
- |d| / avgdl: largo del documento relativo al promedio (b controla cuánto penaliza).
- IDF(t) = ln(1 + (N − n_t + 0.5)/(n_t + 0.5)): los términos raros pesan más.

Complementa a los embeddings: acierta con términos exactos y cortos ("L4", "RBAC",
"SIM swapping", "traceparent") que la búsqueda semántica tiende a diluir.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

# Palabras vacías frecuentes en español e inglés: no ayudan a distinguir documentos.
_VACIAS = set("""
a al algo como con cual cuales cuando de del el ella en entre es esta este esto la las lo los mas o para
por que se si sin sobre su sus un una uno y ya qué cuál cuáles cómo dónde cuándo hay son ser
the a an and are as at be by for from has have how in is it of on or that the their this to was what
when where which why with does do can
""".split())


def tokenizar(texto: str) -> list[str]:
    """Minúsculas, sin tildes, separado por caracteres no alfanuméricos, sin palabras vacías."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+", texto) if t not in _VACIAS and (len(t) > 1 or t.isdigit())]


class BM25:
    def __init__(self, documentos: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.frecuencias = [Counter(tokenizar(d)) for d in documentos]
        self.largos = [sum(f.values()) for f in self.frecuencias]
        self.promedio = sum(self.largos) / len(self.largos)
        n = len(documentos)
        df = Counter(t for f in self.frecuencias for t in f)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def puntajes(self, consulta: str) -> list[float]:
        terminos = tokenizar(consulta)
        resultado = []
        for frec, largo in zip(self.frecuencias, self.largos):
            norma = self.k1 * (1 - self.b + self.b * largo / self.promedio)
            resultado.append(sum(
                self.idf[t] * frec[t] * (self.k1 + 1) / (frec[t] + norma)
                for t in terminos if t in frec
            ))
        return resultado

    def buscar(self, consulta: str, n: int) -> list[int]:
        """Índices de los n documentos con mayor puntaje (> 0)."""
        p = self.puntajes(consulta)
        orden = sorted(range(len(p)), key=lambda i: p[i], reverse=True)
        return [i for i in orden[:n] if p[i] > 0]
