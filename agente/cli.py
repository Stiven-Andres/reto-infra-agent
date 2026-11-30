"""Prueba el agente desde la terminal.

Uso:
    python -m agente.cli "¿Qué es el teorema CAP?" ["otra pregunta" ...] [--trazas ruta.jsonl]
Mientras no esté el modelo generador (paso 9) usa la plantilla determinista.
"""

import argparse
import json
from pathlib import Path

from agente.agente import Agente, generador_plantilla
from ingesta.config import RAIZ
from rag.recuperador import Recuperador


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("preguntas", nargs="+")
    parser.add_argument("--trazas", type=Path, default=RAIZ / "trazas" / "desarrollo.jsonl")
    args = parser.parse_args()

    agente = Agente(Recuperador(), generador_plantilla, args.trazas)
    for pregunta in args.preguntas:
        r = agente.responder(pregunta, conversacion="cli")
        t = r.traza
        print(f"\n### {pregunta}")
        print(f"clasificación: {t['clasificacion']['tipo']} ({t['clasificacion']['regla']}) -> final: {t['tipo_final']}")
        if "herramienta" in t:
            print("herramienta:", json.dumps({k: t["herramienta"][k] for k in ("operacion", "argumentos")}, ensure_ascii=False))
        if "recuperacion" in t:
            print("recuperados:", ", ".join(f"{x['doc_id']} {x['ubicacion']} ({x['similitud']})" for x in t["recuperacion"]))
        if "correccion" in t:
            print("corrección:", t["correccion"]["motivo"])
        print("latencia (ms):", t["latencia_ms"])


if __name__ == "__main__":
    main()
