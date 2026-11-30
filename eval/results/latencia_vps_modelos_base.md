# Latencia de los modelos base en el VPS

- Fecha: 2026-11-30
- VPS: AWS EC2 `c7i.xlarge` (4 vCPU Intel Xeon Platinum 8488C, 7,6 GiB de RAM, 61 GB de disco), Ubuntu 24.04.5, región us-east-1
- Servidor de inferencia: Ollama 0.40.19 en Docker, solo CPU, cuantización Q4_K_M, contexto 4096, máximo 400 tokens de salida
- Script: `python -m eval.latencia_modelos <modelo>` dentro del contenedor del bot. Una pregunta de calentamiento que no se mide, y un solo modelo cargado a la vez.
- Las preguntas de prueba no son del conjunto de comparación congelado. El informe de latencia oficial se hará con las diez preguntas de comparación, sobre el modelo base y el ajustado.

| Tipo | Pregunta | qwen3:1.7b | qwen3:4b-instruct |
|---|---|---|---|
| rag | ¿Cuál es la diferencia entre un balanceador L4 y uno L7? (~1.530 tokens de entrada) | 33,4 s | 93,5 s |
| rag | ¿Qué es el principio de menor privilegio? (~1.040 tokens) | 24,6 s | 73,4 s |
| tool | Dos servidores de 99,5 % en redundancia (~740 tokens) | 16,0 s | 35,1 s |
| direct | ¿Qué temas manejas? (~460 tokens) | 14,6 s | 15,5 s |
| **Promedio** | | **22,2 s** | **54,4 s** |
| Velocidad de escritura media | | 9,4 tokens/s | 4,6 tokens/s |
| RAM del modelo cargado (`ollama ps`) | | 1,9 GB | 3,6 GB |

**Observación:** con el 1.7B ya cargado, intentar cargar también el 4B hizo que el sistema matara el proceso por falta de memoria (`signal: killed`). En producción se carga un solo modelo.

**Decisión:** `qwen3:1.7b` como modelo base del fine-tuning y de producción.
