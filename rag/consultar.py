"""Consulta de prueba sobre el corpus.

Uso:
    python -m rag.consultar "¿Qué es el SLA compuesto?" [-k 4] [--modo vector|bm25|hibrido]
"""

import argparse

from ingesta.config import MODO_RECUPERACION
from rag.recuperador import Recuperador


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pregunta")
    parser.add_argument("-k", type=int, default=4)
    parser.add_argument("--modo", default=MODO_RECUPERACION, choices=["vector", "bm25", "hibrido"])
    args = parser.parse_args()
    for i, r in enumerate(Recuperador().recuperar(args.pregunta, args.k, args.modo), start=1):
        print(f"[{i}] {r.metadatos['doc_id']} — {r.metadatos['ubicacion']}  (puntaje {r.puntaje:.4f})")
        print("    " + r.texto[:300].replace("\n", " ") + "\n")


if __name__ == "__main__":
    main()
