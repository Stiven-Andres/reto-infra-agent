"""Mide recall@k del RAG sobre el conjunto de evaluación (data/eval_questions.json).

Una pregunta es acierto si entre los k primeros fragmentos recuperados hay al menos
uno de sus fuentes esperadas (mismo doc_id y misma ubicación). Además del k
declarado se reportan k=1 y k=8 como referencia, y la posición del primer acierto.

Uso:
    python -m eval.recall_at_k                        # configuración del agente (gemma, vector)
    python -m eval.recall_at_k --perfil mpnet --modo hibrido
    python -m eval.recall_at_k --matriz               # todos los perfiles indexados × todos los modos
Escribe las tablas en eval/results/.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import chromadb

from ingesta.config import DIRECTORIO_CHROMA, MODO_RECUPERACION, PERFIL, PERFILES
from rag.recuperador import Recuperador

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "eval" / "results"
K_MAX = 8
MODOS = ["vector", "bm25", "hibrido"]


def evaluar(recuperador: Recuperador, modo: str, preguntas: list[dict]) -> list[tuple]:
    filas = []
    for p in preguntas:
        resultados = recuperador.recuperar(p["pregunta"], k=K_MAX, modo=modo)
        esperadas = {(f["doc_id"], f["ubicacion"]) for f in p["fuentes"]}
        recuperadas = [(r.metadatos["doc_id"], r.metadatos["ubicacion"]) for r in resultados]
        posicion = next((i for i, x in enumerate(recuperadas, 1) if x in esperadas), None)
        primero = f"{recuperadas[0][0]} — {recuperadas[0][1]}" if recuperadas else "—"
        filas.append((p["id"], p["tema"], posicion, primero))
    return filas


def aciertos(filas: list[tuple], k: int) -> int:
    return sum(1 for _, _, pos, _ in filas if pos is not None and pos <= k)


def informe(perfil: str, modo: str, filas: list[tuple], k: int, total_fragmentos: int) -> str:
    n = len(filas)
    lineas = [
        f"# Recall@k — perfil `{perfil}` ({PERFILES[perfil].modelo}), modo `{modo}`",
        "",
        f"- Fragmentos indexados: {total_fragmentos} · Preguntas: {n} · k declarado: **{k}**",
        "",
        "| k | Aciertos | Recall |",
        "|---|---|---|",
    ]
    for kk in sorted({1, k, K_MAX}):
        marca = " (declarado)" if kk == k else ""
        lineas.append(f"| {kk}{marca} | {aciertos(filas, kk)}/{n} | {aciertos(filas, kk) / n:.0%} |")
    lineas += ["", "| ID | Tema | Posición del primer acierto | Primer fragmento recuperado |", "|---|---|---|---|"]
    for pid, tema, pos, primero in filas:
        lineas.append(f"| {pid} | {tema} | {pos if pos else f'no está en top {K_MAX}'} | {primero} |")
    return "\n".join(lineas) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--perfil", default=PERFIL.nombre, choices=PERFILES)
    parser.add_argument("--modo", default=MODO_RECUPERACION, choices=MODOS)
    parser.add_argument("--matriz", action="store_true", help="evalúa todos los perfiles indexados y todos los modos")
    args = parser.parse_args()

    datos = json.loads((RAIZ / "data" / "eval_questions.json").read_text(encoding="utf-8"))
    k, preguntas = datos["k"], datos["preguntas"]
    RESULTADOS.mkdir(parents=True, exist_ok=True)

    indexadas = {c.name for c in chromadb.PersistentClient(path=str(DIRECTORIO_CHROMA)).list_collections()}
    perfiles = [p for p in PERFILES if PERFILES[p].coleccion in indexadas] if args.matriz else [args.perfil]
    modos = MODOS if args.matriz else [args.modo]

    resumen = ["# Comparación de configuraciones de recuperación", "",
               f"{len(preguntas)} preguntas de `data/eval_questions.json`.", "",
               "| Perfil | Modo | Recall@1 | Recall@4 | Recall@8 |", "|---|---|---|---|---|"]
    for perfil in perfiles:
        recuperador = Recuperador(PERFILES[perfil])
        for modo in modos:
            filas = evaluar(recuperador, modo, preguntas)
            texto = informe(perfil, modo, filas, k, recuperador.coleccion.count())
            (RESULTADOS / f"recall_{perfil}_{modo}.md").write_text(texto, encoding="utf-8")
            n = len(filas)
            resumen.append(f"| {perfil} | {modo} | {aciertos(filas, 1)}/{n} | **{aciertos(filas, k)}/{n}** | {aciertos(filas, K_MAX)}/{n} |")
            print(f"{perfil:6} {modo:8} recall@1={aciertos(filas, 1):2}/{n}  recall@{k}={aciertos(filas, k):2}/{n}  recall@{K_MAX}={aciertos(filas, K_MAX):2}/{n}")
    if args.matriz:
        (RESULTADOS / "comparacion_recuperacion.md").write_text("\n".join(resumen) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
