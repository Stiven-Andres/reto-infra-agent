"""Mide la RAM y la latencia de consulta del recuperador para un perfil de embeddings.

Uso:
    python -m eval.recursos_recuperacion --perfil gemma
Se ejecuta un proceso por perfil para que la RAM medida no mezcle modelos.
"""

import argparse
import json
import statistics
import time
from pathlib import Path

import psutil

from ingesta.config import PERFILES
from rag.recuperador import Recuperador

RAIZ = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--perfil", required=True, choices=PERFILES)
    parser.add_argument("--modo", default="vector")
    args = parser.parse_args()

    proceso = psutil.Process()
    ram_inicial = proceso.memory_info().rss / 2**20
    t0 = time.perf_counter()
    recuperador = Recuperador(PERFILES[args.perfil])
    carga = time.perf_counter() - t0

    preguntas = [p["pregunta"] for p in json.loads((RAIZ / "data" / "eval_questions.json").read_text(encoding="utf-8"))["preguntas"]]
    recuperador.recuperar(preguntas[0], modo=args.modo)  # calentamiento
    tiempos = []
    for p in preguntas:
        t = time.perf_counter()
        recuperador.recuperar(p, k=4, modo=args.modo)
        tiempos.append((time.perf_counter() - t) * 1000)

    print(json.dumps({
        "perfil": args.perfil, "modo": args.modo,
        "ram_mb": round(proceso.memory_info().rss / 2**20 - ram_inicial),
        "carga_s": round(carga, 1),
        "latencia_ms_mediana": round(statistics.median(tiempos)),
        "latencia_ms_max": round(max(tiempos)),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
