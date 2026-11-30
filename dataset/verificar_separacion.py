"""Verifica que el dataset de entrenamiento no contenga preguntas de evaluación ni de comparación.

Procedimiento (declarado en el README):
1. Coincidencia literal: se normaliza el texto (minúsculas, sin tildes ni signos) y se compara.
2. Reformulaciones: similitud coseno entre embeddings (mismo modelo del RAG, embeddinggemma)
   de cada pregunta de entrenamiento contra las 28 preguntas congeladas
   (18 de data/eval_questions.json + 10 de data/comparison_questions.json).
   Toda pareja con similitud >= UMBRAL se revisa a mano; si es una reformulación, la
   pregunta de entrenamiento se elimina o se reemplaza.

Escribe el detalle en data/dataset/separacion.csv (la evidencia para el README).

Uso:
    python -m dataset.verificar_separacion
"""

from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

from ingesta.config import CACHE_MODELOS, PERFIL

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
UMBRAL = 0.85


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", texto))


def preguntas_congeladas() -> list[tuple[str, str]]:
    eval_ = json.loads((DATOS / "eval_questions.json").read_text(encoding="utf-8"))["preguntas"]
    comp = json.loads((DATOS / "comparison_questions.json").read_text(encoding="utf-8"))["preguntas"]
    return [(p["id"], p["pregunta"]) for p in eval_ + comp]


def preguntas_entrenamiento() -> list[tuple[str, str]]:
    datos = json.loads((DATOS / "dataset" / "preguntas.json").read_text(encoding="utf-8"))
    return [(f"{tipo}-{i:03d}", p) for tipo in ("rag", "sin_respuesta", "herramienta", "directo", "fuera_de_alcance")
            for i, p in enumerate(datos[tipo], start=1)]


def main() -> int:
    congeladas, entrenamiento = preguntas_congeladas(), preguntas_entrenamiento()
    modelo = TextEmbedding(PERFIL.modelo, cache_dir=str(CACHE_MODELOS))

    def vectores(textos):
        v = np.array(list(modelo.embed([PERFIL.consulta(t) for t in textos])), dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    vc, ve = vectores([p for _, p in congeladas]), vectores([p for _, p in entrenamiento])
    similitud = ve @ vc.T
    normal_congeladas = {normalizar(p): i for i, p in congeladas}

    filas, alertas = [], []
    for fila, (id_e, pregunta) in enumerate(entrenamiento):
        j = int(similitud[fila].argmax())
        s = float(similitud[fila, j])
        literal = normalizar(pregunta) in normal_congeladas
        filas.append([id_e, pregunta, congeladas[j][0], congeladas[j][1], f"{s:.3f}", "sí" if literal else "no"])
        if literal or s >= UMBRAL:
            alertas.append((id_e, pregunta, congeladas[j][0], congeladas[j][1], s, literal))

    salida = DATOS / "dataset" / "separacion.csv"
    with salida.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id_entrenamiento", "pregunta", "id_congelada_mas_parecida", "pregunta_congelada", "similitud", "coincidencia_literal"])
        w.writerows(filas)

    maximos = sorted(similitud.max(axis=1), reverse=True)
    print(f"{len(entrenamiento)} preguntas de entrenamiento vs {len(congeladas)} congeladas · umbral {UMBRAL}")
    print(f"Similitud máxima: {maximos[0]:.3f} · percentil 90: {maximos[len(maximos) // 10]:.3f}")
    print(f"Para revisar a mano: {len(alertas)}")
    for id_e, p, id_c, pc, s, lit in sorted(alertas, key=lambda x: -x[4]):
        print(f"  {s:.3f}{' (LITERAL)' if lit else ''}  {id_e}: {p}\n         ~ {id_c}: {pc}")
    print(f"Detalle en {salida}")
    return 1 if any(lit for *_, lit in alertas) else 0


if __name__ == "__main__":
    sys.exit(main())
