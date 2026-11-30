"""Verifica que Ollama arma exactamente el mismo texto que se usó en el entrenamiento.

Para cada modelo genera una respuesta corta con temperatura 0 de dos formas:
1. /api/chat con los mensajes (Ollama aplica la plantilla del Modelfile);
2. /api/generate con raw=true y el texto armado a mano con training/plantilla.py
   (exactamente el prefijo con el que se entrenó).
Si las dos salidas son idénticas, la plantilla de Ollama coincide con la del entrenamiento.

Uso (dentro del contenedor del bot):
    python -m eval.verificar_plantilla reto-infra-base reto-infra-ajustado
"""

import json
import os
import sys
import urllib.request

from agente.prompt import mensajes
from training.plantilla import PREFIJO_RESPUESTA

URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OPCIONES = {"temperature": 0, "seed": 1, "num_predict": 60, "num_ctx": 4096}


def _post(ruta: str, cuerpo: dict) -> dict:
    peticion = urllib.request.Request(f"{URL}{ruta}", data=json.dumps(cuerpo).encode(),
                                      headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=300) as r:
        return json.load(r)


def main() -> int:
    msgs = mensajes("direct", "Hola", "")
    sistema, usuario = msgs[0]["content"], msgs[1]["content"]
    texto_entrenamiento = (f"<|im_start|>system\n{sistema}<|im_end|>\n"
                           f"<|im_start|>user\n{usuario}<|im_end|>\n{PREFIJO_RESPUESTA}")
    fallos = 0
    for modelo in sys.argv[1:]:
        # think=false, igual que en producción (agente/generador.py)
        chat = _post("/api/chat", {"model": modelo, "messages": msgs, "stream": False, "think": False,
                                   "options": OPCIONES})
        raw = _post("/api/generate", {"model": modelo, "prompt": texto_entrenamiento, "raw": True,
                                      "stream": False, "options": OPCIONES})
        a, b = chat["message"]["content"], raw["response"]
        iguales = a.strip() == b.strip()
        fallos += not iguales
        print(f"== {modelo}: {'IDÉNTICAS' if iguales else 'DISTINTAS'} "
              f"(tokens de entrada: chat={chat.get('prompt_eval_count')}, raw={raw.get('prompt_eval_count')})")
        print("   chat:", a[:150].replace("\n", " "))
        if not iguales:
            print("   raw: ", b[:150].replace("\n", " "))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
