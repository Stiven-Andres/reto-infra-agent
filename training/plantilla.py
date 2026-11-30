"""Plantilla de chat explícita del modelo generador (Qwen3 en modo sin razonamiento).

Se usa IDÉNTICA en tres lugares, para que entre el modelo base y el ajustado solo cambien los pesos:
1. el texto de entrenamiento (training/finetune_qwen3_colab.ipynb la copia literal),
2. el Modelfile del modelo ajustado en Ollama,
3. el Modelfile del modelo base de la comparación.

Es el formato nativo de Qwen3 sin razonamiento: un bloque <think></think> vacío antes de la
respuesta (documentación de Unsloth sobre Qwen3: "For NON thinking mode, we purposely
enclose <think> and </think> with nothing").
"""

PREFIJO_RESPUESTA = "<|im_start|>assistant\n<think>\n\n</think>\n\n"


def texto_entrenamiento(sistema: str, usuario: str, respuesta: str) -> str:
    """Texto completo de un ejemplo; la pérdida se calcula solo sobre `respuesta<|im_end|>`."""
    return (f"<|im_start|>system\n{sistema}<|im_end|>\n"
            f"<|im_start|>user\n{usuario}<|im_end|>\n"
            f"{PREFIJO_RESPUESTA}{respuesta}<|im_end|>\n")


# Plantilla Go de Ollama que produce exactamente el mismo prefijo en inferencia (/api/chat).
TEMPLATE_OLLAMA = (
    '{{- range .Messages }}'
    '{{- if eq .Role "system" }}<|im_start|>system\n{{ .Content }}<|im_end|>\n'
    '{{ else if eq .Role "user" }}<|im_start|>user\n{{ .Content }}<|im_end|>\n'
    '{{ else if eq .Role "assistant" }}<|im_start|>assistant\n<think>\n\n</think>\n\n{{ .Content }}<|im_end|>\n'
    '{{ end }}'
    '{{- end }}'
    '<|im_start|>assistant\n<think>\n\n</think>\n\n'
)


def modelfile(origen: str) -> str:
    """Modelfile de Ollama con la plantilla explícita. `origen`: ruta al GGUF o modelo existente."""
    return (f"FROM {origen}\n"
            f'TEMPLATE """{TEMPLATE_OLLAMA}"""\n'
            'PARAMETER stop "<|im_end|>"\n'
            'PARAMETER stop "<|im_start|>"\n')
