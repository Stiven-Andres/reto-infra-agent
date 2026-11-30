"""Ensambla y valida el dataset de entrenamiento (data/dataset/train.jsonl).

Cada línea es un ejemplo en formato chat, igual al de producción:
    {"id": ..., "tipo": ..., "messages": [system, user, assistant]}
- system:    agente.prompt.PROMPT_SISTEMA (el prompt congelado)
- user:      la entrada construida por dataset/construir_entradas.py
- assistant: la respuesta ideal:
    rag / directo / fuera_de_alcance -> redactada a mano en data/dataset/respuestas/*.json
    sin_respuesta                    -> texto fijo del prompt ("No encontré esa información…")
    herramienta                      -> dataset/plantilla_herramienta.py sobre el resultado real

Validaciones (si alguna falla, el script termina con error y no escribe el archivo):
- cada [n] citado existe entre los fragmentos del ejemplo;
- cada línea de "Fuentes" es exactamente "[n] <título>, <ubicación>" del fragmento n;
- todo [n] citado en el texto aparece en "Fuentes" y viceversa;
- "No encontré…", herramienta, directo y fuera de alcance no llevan citas ni "Fuentes";
- ninguna respuesta supera ~200 palabras (la regla del prompt);
- ningún ejemplo queda sin respuesta.

Uso:
    python -m dataset.ensamblar
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from agente.prompt import PROMPT_SISTEMA
from dataset.plantilla_herramienta import respuesta_herramienta

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "data" / "dataset"
NO_ENCONTRADO = "No encontré esa información en el material disponible."
MAX_PALABRAS = 200


def _cargar_respuestas() -> dict[str, str]:
    respuestas = {}
    for archivo in sorted((CARPETA / "respuestas").glob("*.json")):
        respuestas.update(json.loads(archivo.read_text(encoding="utf-8")))
    return respuestas


def _validar_rag(e: dict, texto: str) -> list[str]:
    errores = []
    if texto == NO_ENCONTRADO:
        return errores
    if "\n\nFuentes:\n" not in texto:
        return ["falta la sección 'Fuentes:'"]
    cuerpo, fuentes = texto.split("\n\nFuentes:\n", 1)
    citadas_texto = {int(n) for n in re.findall(r"\[(\d+)\]", cuerpo)}
    lineas = fuentes.strip().splitlines()
    citadas_fuentes = set()
    for linea in lineas:
        m = re.fullmatch(r"\[(\d+)\] (.+)", linea)
        if not m:
            errores.append(f"línea de Fuentes mal formada: {linea!r}")
            continue
        n = int(m.group(1))
        citadas_fuentes.add(n)
        if not 1 <= n <= len(e["fragmentos"]):
            errores.append(f"[{n}] no existe (hay {len(e['fragmentos'])} fragmentos)")
            continue
        f = e["fragmentos"][n - 1]
        esperado = f"{f['titulo']}, {f['ubicacion']}"
        if m.group(2) != esperado:
            errores.append(f"[{n}] dice {m.group(2)!r}, debe ser {esperado!r}")
    if citadas_texto != citadas_fuentes:
        errores.append(f"citas en el texto {sorted(citadas_texto)} ≠ en Fuentes {sorted(citadas_fuentes)}")
    if not citadas_texto:
        errores.append("no cita ningún fragmento")
    return errores


def _validar_sin_citas(texto: str) -> list[str]:
    errores = []
    if "Fuentes:" in texto:
        errores.append("no debe llevar 'Fuentes'")
    if re.search(r"\[\d+\]", texto):
        errores.append("no debe llevar citas [n]")
    return errores


def main() -> int:
    entradas = [json.loads(l) for l in (CARPETA / "entradas.jsonl").read_text(encoding="utf-8").splitlines()]
    redactadas = _cargar_respuestas()
    ejemplos, problemas = [], []

    for e in entradas:
        if e.get("subtipo") == "sin_respuesta":
            respuesta = NO_ENCONTRADO
        elif e["tipo"] == "tool":
            respuesta = respuesta_herramienta(e["pregunta"], e["llamadas"])
        else:
            respuesta = redactadas.get(e["id"])
        if not respuesta:
            problemas.append(f"{e['id']}: sin respuesta")
            continue

        errores = _validar_rag(e, respuesta) if e["tipo"] == "rag" else _validar_sin_citas(respuesta)
        palabras = len(respuesta.split())
        if palabras > MAX_PALABRAS:
            errores.append(f"{palabras} palabras (> {MAX_PALABRAS})")
        problemas += [f"{e['id']}: {err}" for err in errores]

        tipo = e.get("subtipo", e["tipo"])
        ejemplos.append({"id": e["id"], "tipo": tipo, "messages": [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": e["mensaje_usuario"]},
            {"role": "assistant", "content": respuesta},
        ]})

    if problemas:
        print(f"{len(problemas)} problemas; no se escribió train.jsonl:")
        for p in problemas:
            print("  -", p)
        return 1

    salida = CARPETA / "train.jsonl"
    with salida.open("w", encoding="utf-8") as f:
        for ej in ejemplos:
            f.write(json.dumps(ej, ensure_ascii=False) + "\n")
    conteo = Counter(ej["tipo"] for ej in ejemplos)
    no_encontrado = sum(1 for ej in ejemplos if ej["messages"][2]["content"] == NO_ENCONTRADO)
    print(f"{len(ejemplos)} ejemplos válidos escritos en {salida}")
    print("Por tipo:", dict(conteo), f"| respuestas 'No encontré': {no_encontrado}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
