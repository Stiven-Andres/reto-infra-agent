"""Verifica que cada pregunta de evaluación esté respaldada por el corpus.

Para cada pregunta comprueba que:
1. Cada fuente esperada (doc_id + ubicación) existe como sección extraída.
2. La frase de evidencia aparece en el texto de al menos una de esas fuentes.

Uso:
    python -m eval.verificar_eval
"""

import json
import sys
from pathlib import Path

from ingesta.extraer import extraer_corpus

DATOS = Path(__file__).resolve().parent.parent / "data"
ARCHIVOS = [DATOS / "eval_questions.json", DATOS / "comparison_questions.json"]


def main() -> int:
    # Solo las preguntas con fuentes en el corpus (las de herramienta y directas no las tienen)
    preguntas = [p for a in ARCHIVOS for p in json.loads(a.read_text(encoding="utf-8"))["preguntas"] if "fuentes" in p]
    secciones = {}
    for s in extraer_corpus():
        secciones.setdefault((s.doc_id, s.ubicacion), []).append(s.texto)

    errores = 0
    for p in preguntas:
        faltantes = [f for f in p["fuentes"] if (f["doc_id"], f["ubicacion"]) not in secciones]
        textos = [t for f in p["fuentes"] for t in secciones.get((f["doc_id"], f["ubicacion"]), [])]
        con_evidencia = any(p["evidencia"].lower() in t.lower() for t in textos)
        ok = not faltantes and con_evidencia
        errores += not ok
        detalle = ""
        if faltantes:
            detalle += f" fuentes inexistentes: {[f['doc_id'] + ' / ' + f['ubicacion'] for f in faltantes]}"
        if not con_evidencia:
            detalle += f" evidencia «{p['evidencia']}» no encontrada"
        print(f"[{'ok' if ok else 'ERROR'}] {p['id']}{detalle}")
    print(f"\n{len(preguntas) - errores}/{len(preguntas)} preguntas verificadas")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
