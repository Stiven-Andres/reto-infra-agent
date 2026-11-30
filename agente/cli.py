"""Prueba el agente desde la terminal.

Uso:
    python -m agente.cli "¿Qué es el teorema CAP?" ["otra pregunta" ...]
        [--generador ollama|plantilla] [--modelo qwen3:1.7b] [--trazas ruta.jsonl]
"""

import argparse
import json
from pathlib import Path

from agente.agente import Agente, generador_plantilla
from agente.generador import MODELO_GENERADOR, GeneradorOllama
from ingesta.config import RAIZ
from rag.recuperador import Recuperador


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("preguntas", nargs="+")
    parser.add_argument("--generador", choices=["ollama", "plantilla"], default="ollama")
    parser.add_argument("--modelo", default=MODELO_GENERADOR)
    parser.add_argument("--trazas", type=Path, default=RAIZ / "trazas" / "desarrollo.jsonl")
    args = parser.parse_args()

    generar = GeneradorOllama(args.modelo) if args.generador == "ollama" else generador_plantilla
    agente = Agente(Recuperador(), generar, args.trazas)
    for pregunta in args.preguntas:
        r = agente.responder(pregunta, conversacion="cli")
        t = r.traza
        print(f"\n### {pregunta}")
        print(f"clasificación: {t['clasificacion']['tipo']} ({t['clasificacion']['regla']}) -> final: {t['tipo_final']}")
        if "herramienta" in t:
            print("herramienta:", json.dumps([{k: c[k] for k in ("operacion", "argumentos")} for c in t["herramienta"]], ensure_ascii=False))
        if "recuperacion" in t:
            print("recuperados:", ", ".join(f"{x['doc_id']} {x['ubicacion']} ({x['similitud']})" for x in t["recuperacion"]))
        if "correccion" in t:
            print("corrección:", t["correccion"]["motivo"])
        print("latencia (ms):", t["latencia_ms"])
        if getattr(generar, "ultima_metrica", None):
            print("métricas del modelo:", generar.ultima_metrica)
        print("--- respuesta ---")
        print(r.texto)


if __name__ == "__main__":
    main()
