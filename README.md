# Agente de IA para Infraestructura de TI — Ruta 1 (fine-tuning)

Agente especializado en Infraestructura de TI con RAG, herramienta de cálculo propia,
lógica de decisión escrita a mano, modelo ajustado con LoRA/QLoRA y canal de Telegram,
desplegado con Docker Compose en un VPS.

> Estado: en construcción.

## Decisiones de diseño

| Decisión | Elección | Justificación |
|---|---|---|
| Herramienta propia | Calculadora de disponibilidad y SLA | Fórmulas propias y verificables con tests exactos (serie, paralelo, downtime permitido, cumplimiento de SLA); casos límite claros; se relaciona con documentos del corpus sobre SLO/SLA. |
| Núcleo del corpus | Presentaciones del curso (indexadas localmente, no publicadas en el repo) | Cubren exactamente los temas de la asignatura y permiten citar por diapositiva. Son material del curso, así que el repositorio solo las lista en `corpus/sources.md`. |
| Complemento del corpus | Fuentes primarias públicas: las citadas en clase, RFC de seguridad, el libro de SRE de Google y artículos sobre CAP/PACELC | Son verificables y de acceso libre, y amplían los temas de las diapositivas con la fuente original. |
| Almacenamiento de fuentes públicas | Script `scripts/download_corpus.py` + `corpus/manifest.json`; los archivos no se suben | Algunas fuentes (libro SRE, artículos de IEEE/ACM) no permiten redistribución. El script hace reproducible el corpus y registra el SHA-256 de cada archivo. |
| Versión de TLS 1.3 | RFC 9846 en lugar del RFC 8446 | El RFC 8446 quedó obsoleto en julio de 2026. |
| Texto de diapositivas en imagen | Transcripción manual revisada por el autor, en lugar de OCR | Son 24 imágenes con diseño (columnas, diagramas) donde el OCR produce texto desordenado. La transcripción literal es fiel y verificable. |
| Modelo de embeddings | `paraphrase-multilingual-mpnet-base-v2` local vía fastembed (ONNX, sin PyTorch); provisional hasta medir recall@k | Es multilingüe (pregunta en español, corpus en español e inglés) y admite 512 tokens, suficiente para fragmentos de ~800 caracteres. Medido: ~1,4 GB de RAM; similitud ES–EN del mismo tema 0,96 frente a 0,32 entre temas distintos. Se descartó `paraphrase-multilingual-MiniLM-L12-v2` porque trunca a 128 tokens y cortaría los fragmentos. |
| Base vectorial | Chroma embebida y persistente (`chroma_data/`), distancia coseno | No necesita un servidor aparte y guarda los metadatos de cita junto a cada fragmento. |
| Unidad de cita y fragmentación | Diapositiva, página, sección de RFC o sección web; fragmentos de ~800 caracteres con 150 de solapamiento que no cruzan secciones | Cada fragmento conserva una única cita exacta. El solapamiento evita partir una idea entre dos fragmentos. |
| Conjunto de evaluación | 18 preguntas (~70 % del material del curso, ~30 % de fuentes públicas), k = 4; 10 preguntas de comparación (5 RAG, 3 herramienta, 2 directas) distintas de las anteriores | Cada respuesta esperada se verifica automáticamente contra el texto del corpus (`eval/verificar_eval.py`). Ambos archivos se congelan con un commit antes de crear el dataset de entrenamiento, para evitar la fuga de datos. |
| Convención de la herramienta | Año = 8760 h, mes = 730 h | Es la convención de las diapositivas del curso (99,9 % → ~8,7 h/año, ~43,8 min/mes). |
| Fuente para IaC | Documentación oficial de Terraform en lugar de la presentación externa de IaC | La presentación contiene datos desactualizados (licencia MPL 2.0, archivo `terraform.state`). El RAG respondería con ellos como si fueran ciertos. |

## Configuración de secretos

1. Copia `.env.example` como `.env`.
2. Llena los valores. El archivo `.env` está excluido del control de versiones.

## Construir el corpus y el índice

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/download_corpus.py   # fuentes públicas -> corpus/publico/
.\.venv\Scripts\python.exe -m ingesta.indexar           # extrae, fragmenta e indexa en chroma_data/
```

El material del curso (`corpus/curso/`) no se publica en el repositorio. Las diapositivas que son imagen (C3 y C6) se indexan desde sus transcripciones en `corpus/curso/transcripciones/`.

## Secciones pendientes

- Requisitos y pasos para levantar el proyecto
- Diagrama de arquitectura
- Corpus y fuentes
- Declaración de separación entre datos de entrenamiento y de evaluación
- Función de cada modelo y justificación
- Resultados: recall@k, comparación base vs ajustado, latencia
