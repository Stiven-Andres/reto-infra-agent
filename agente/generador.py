"""Generador de respuestas con un modelo servido por Ollama (API HTTP /api/chat).

Se usa solo la librería estándar (urllib) para no agregar dependencias.
"""

from __future__ import annotations

import json
import os
import urllib.request

from agente.prompt import mensajes

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODELO_GENERADOR = os.getenv("GENERATOR_MODEL", "qwen3:1.7b")

OPCIONES = {
    "temperature": 0.2,   # respuestas estables: importa el formato, no la creatividad
    "num_predict": 400,   # tope de tokens generados (limita la latencia en CPU)
    "num_ctx": 4096,      # cabe el prompt de sistema + 4 fragmentos + la pregunta
}
TIMEOUT_S = 300


class GeneradorOllama:
    def __init__(self, modelo: str = MODELO_GENERADOR, url: str = OLLAMA_URL, opciones: dict | None = None):
        self.modelo, self.url = modelo, url.rstrip("/")
        self.opciones = {**OPCIONES, **(opciones or {})}

    def __call__(self, tipo: str, pregunta: str, contexto: str) -> str:
        cuerpo = {
            "model": self.modelo,
            "messages": mensajes(tipo, pregunta, contexto),
            "stream": False,
            "think": False,  # sin modo de razonamiento: en CPU agrega muchos segundos
            "options": self.opciones,
        }
        peticion = urllib.request.Request(
            f"{self.url}/api/chat",
            data=json.dumps(cuerpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(peticion, timeout=TIMEOUT_S) as respuesta:
            datos = json.loads(respuesta.read())
        ns = 1e9
        self.ultima_metrica = {  # métricas que reporta Ollama, útiles para el informe de latencia
            "tokens_entrada": datos.get("prompt_eval_count"),
            "tokens_salida": datos.get("eval_count"),
            "lectura_entrada_s": round(datos.get("prompt_eval_duration", 0) / ns, 1),   # prefill
            "generacion_salida_s": round(datos.get("eval_duration", 0) / ns, 1),        # decodificación
            "carga_modelo_s": round(datos.get("load_duration", 0) / ns, 1),
            "duracion_total_s": round(datos.get("total_duration", 0) / ns, 1),
        }
        return datos["message"]["content"].strip()
