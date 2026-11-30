"""Calibra el umbral de relevancia que decide si una pregunta está fuera de alcance.

Compara la similitud coseno del mejor fragmento para:
- preguntas del dominio: las 18 de data/eval_questions.json;
- preguntas fuera de tema: una lista propia, distinta del conjunto de comparación.

Uso:
    python -m eval.calibrar_umbral
"""

import json
from pathlib import Path

from rag.recuperador import Recuperador

RAIZ = Path(__file__).resolve().parent.parent

FUERA_DE_TEMA = [
    "¿Cuál es la capital de Francia?",
    "Dame una receta de arepas con queso",
    "¿Quién ganó el mundial de fútbol de 2022?",
    "Recomiéndame un libro de fantasía",
    "¿Cómo aprendo a tocar guitarra?",
    "¿Qué clima hará mañana en Bogotá?",
    "Escribe un poema sobre el mar",
    "¿Cuántas calorías tiene una manzana?",
    "¿Qué series de anime están de moda?",
    "¿Cómo se juega al ajedrez?",
]


def mejor_similitud(recuperador: Recuperador, pregunta: str) -> float:
    return recuperador.recuperar(pregunta, k=1, modo="vector")[0].similitud


def main() -> None:
    r = Recuperador()
    dominio = [p["pregunta"] for p in json.loads((RAIZ / "data" / "eval_questions.json").read_text(encoding="utf-8"))["preguntas"]]
    sim_dominio = sorted((mejor_similitud(r, p), p) for p in dominio)
    sim_fuera = sorted(((mejor_similitud(r, p), p) for p in FUERA_DE_TEMA), reverse=True)

    print("Dominio (las 5 más bajas):")
    for s, p in sim_dominio[:5]:
        print(f"  {s:.3f}  {p}")
    print("Fuera de tema (las 5 más altas):")
    for s, p in sim_fuera[:5]:
        print(f"  {s:.3f}  {p}")
    minimo_dominio, maximo_fuera = sim_dominio[0][0], sim_fuera[0][0]
    print(f"\nMínimo del dominio: {minimo_dominio:.3f} · Máximo fuera de tema: {maximo_fuera:.3f}")
    if minimo_dominio > maximo_fuera:
        print(f"Separables. Punto medio sugerido como umbral: {(minimo_dominio + maximo_fuera) / 2:.3f}")
    else:
        print("No son separables con un solo umbral: hay solapamiento.")


if __name__ == "__main__":
    main()
