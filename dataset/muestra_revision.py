"""Genera una muestra legible del dataset para revisión humana (data/dataset/muestra_revision.md).

La muestra es estratificada por tipo y reproducible (semilla fija). Para cada ejemplo
muestra la pregunta, las fuentes que recibió el modelo (o el resultado de la herramienta)
y la respuesta ideal.

Uso:
    python -m dataset.muestra_revision
"""

import json
import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "data" / "dataset"
POR_TIPO = {"rag": 10, "sin_respuesta": 3, "tool": 4, "direct": 1, "fuera_de_alcance": 2}
SEMILLA = 2026


def main() -> None:
    ejemplos = [json.loads(l) for l in (CARPETA / "train.jsonl").read_text(encoding="utf-8").splitlines()]
    entradas = {e["id"]: e for e in (json.loads(l) for l in (CARPETA / "entradas.jsonl").read_text(encoding="utf-8").splitlines())}
    azar = random.Random(SEMILLA)
    lineas = ["# Muestra para revisión del dataset de entrenamiento", "",
              f"{sum(POR_TIPO.values())} de {len(ejemplos)} ejemplos, estratificados por tipo (semilla {SEMILLA}).", "",
              "Revisa en cada uno: ¿la respuesta usa solo lo que dicen las fuentes?, ¿las citas [n] corresponden?, "
              "¿el formato es el que quieres que aprenda el modelo?", ""]
    for tipo, n in POR_TIPO.items():
        candidatos = [e for e in ejemplos if e["tipo"] == tipo]
        for e in sorted(azar.sample(candidatos, n), key=lambda x: x["id"]):
            entrada = entradas[e["id"]]
            lineas += [f"## {e['id']} ({tipo})", "", f"**Pregunta:** {entrada['pregunta']}", ""]
            if "fragmentos" in entrada:
                lineas.append("**Fragmentos que recibió el modelo:**")
                lineas += [f"{i}. {f['titulo']}, {f['ubicacion']}" for i, f in enumerate(entrada["fragmentos"], 1)]
                if entrada.get("contexto_de"):
                    lineas.append(f"\n_(Fragmentos tomados de otra pregunta a propósito: «{entrada['contexto_de']}»)_")
                lineas.append("")
            if "llamadas" in entrada:
                lineas.append("**Llamadas a la calculadora:** " + "; ".join(
                    f"`{c['operacion']}({json.dumps(c['argumentos'], ensure_ascii=False)})`" for c in entrada["llamadas"]))
                lineas.append("")
            lineas += ["**Respuesta ideal:**", "", e["messages"][2]["content"], "", "---", ""]
    (CARPETA / "muestra_revision.md").write_text("\n".join(lineas), encoding="utf-8")
    print(f"Muestra escrita en {CARPETA / 'muestra_revision.md'}")


if __name__ == "__main__":
    main()
