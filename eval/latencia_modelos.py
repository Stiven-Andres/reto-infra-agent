"""Compara la latencia de varios modelos generadores con las mismas preguntas de prueba.

Para cada modelo: una pregunta de calentamiento (carga el modelo en memoria y no se mide)
y luego las preguntas de prueba, registrando la latencia total y la velocidad de escritura.
Las preguntas NO son del conjunto de comparación congelado.

Uso (dentro del contenedor del bot):
    python -m eval.latencia_modelos qwen3:1.7b qwen3:4b-instruct
"""

import statistics
import sys
import time

from agente.agente import Agente
from agente.generador import GeneradorOllama
from rag.recuperador import Recuperador

CALENTAMIENTO = "Hola"
PREGUNTAS = [
    ("rag", "¿Cuál es la diferencia entre un balanceador L4 y uno L7?"),
    ("rag", "¿Qué es el principio de menor privilegio?"),
    ("tool", "Tengo dos servidores de 99,5 % en redundancia, ¿qué disponibilidad tengo?"),
    ("direct", "¿Qué temas manejas?"),
]


def main() -> None:
    recuperador = Recuperador()
    for modelo in sys.argv[1:]:
        generador = GeneradorOllama(modelo)
        agente = Agente(recuperador, generador, archivo_trazas=None)
        agente.responder(CALENTAMIENTO)
        print(f"\n=== {modelo}")
        totales, velocidades = [], []
        for tipo, pregunta in PREGUNTAS:
            t = time.perf_counter()
            r = agente.responder(pregunta)
            total = time.perf_counter() - t
            m = generador.ultima_metrica
            velocidad = m["tokens_salida"] / m["generacion_salida_s"] if m["generacion_salida_s"] else 0
            totales.append(total)
            velocidades.append(velocidad)
            print(f"{tipo:6} {total:6.1f} s | entrada {m['tokens_entrada']:4} tok en {m['lectura_entrada_s']:5.1f} s | "
                  f"salida {m['tokens_salida']:3} tok a {velocidad:4.1f} tok/s | {pregunta[:50]}")
        print(f"promedio {statistics.mean(totales):.1f} s | velocidad de escritura media {statistics.mean(velocidades):.1f} tok/s")


if __name__ == "__main__":
    main()
