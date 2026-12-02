# Agente de IA para Infraestructura de TI — Ruta 1 (fine-tuning)

Agente especializado en Infraestructura de TI con RAG, herramienta de cálculo propia,
lógica de decisión escrita a mano, modelo ajustado con LoRA/QLoRA y canal de Telegram,
desplegado con Docker Compose en un VPS.

## Arquitectura

```mermaid
flowchart TB
    U["Usuario (app de Telegram)"] <--> TG["Telegram Bot API"]
    TG <-- "HTTPS saliente, long polling<br/>(sin puertos de entrada)" --> CL

    subgraph VPS["VPS: AWS EC2 c7i.xlarge · 4 vCPU · 8 GiB · Ubuntu 24.04 · Docker Compose"]
        subgraph BOT["Contenedor bot"]
            CL{"Clasificador de reglas<br/>agente/clasificador.py"}
            CL -- tool --> TOOL["Calculadora SLA<br/>herramientas/sla.py"]
            CL -- rag --> RAG["Recuperador embeddinggemma-300m<br/>coseno exacto, k = 4"]
            RAG --- CHROMA[("chroma_data/<br/>índice Chroma")]
            RAG -- "similitud < 0,37" --> FUERA["fuera de alcance"]
            TOOL --> LOOP["Loop de decisión<br/>agente/agente.py"]
            RAG -- "fragmentos con cita" --> LOOP
            CL -- direct --> LOOP
            FUERA --> LOOP
            LOOP --> TRZ[("trazas/trazas.jsonl")]
        end
        subgraph OLL["Contenedor ollama 0.40.19 (sin puertos publicados)"]
            GEN["reto-infra-ajustado<br/>Qwen3-1.7B + LoRA · GGUF Q4_K_M"]
        end
        LOOP <-- "prompt + contexto / respuesta final<br/>think=false" --> GEN
    end

    subgraph OFF["Fuera de línea: equipo de desarrollo y Google Colab"]
        CORP["Corpus: curso + 27 fuentes públicas"] --> ING["ingesta/: extraer, fragmentar, indexar"]
        DS["train.jsonl: 160 ejemplos"] --> COLAB["Colab T4: QLoRA con Unsloth"] --> HF["Hugging Face: GGUF"]
    end

    ING -. "índice copiado al VPS" .-> CHROMA
    HF -. "servicios preparar + crear-modelos" .-> GEN
```

| Componente | Modelo / tecnología | Función |
|---|---|---|
| Clasificador | Reglas escritas a mano (sin modelo) | Decide la ruta: `tool`, `rag` o `direct` |
| Recuperador | `google/embeddinggemma-300m` vía fastembed (ONNX, CPU) + Chroma | Convierte la pregunta en vector y trae los 4 fragmentos más parecidos, con su cita |
| Herramienta | Calculadora propia en Python | Serie, paralelo, caída permitida, MTTF/MTTR y cumplimiento de SLA |
| Generador | `reto-infra-ajustado`: Qwen3-1.7B con LoRA (QLoRA), GGUF Q4_K_M, servido por Ollama | Redacta la respuesta final a partir del contexto (fragmentos o resultado de la herramienta) |
| Modelo de comparación | `reto-infra-base`: Qwen3-1.7B sin ajustar, con la misma plantilla | Solo se usa en la comparación base vs ajustado |
| Canal | Telegram Bot API con long polling | Recibe los mensajes y devuelve las respuestas; no necesita IP pública de entrada |

## Despliegue rápido (evaluación)

Requisitos del servidor: Linux con Docker Engine y el plugin Compose (o Docker Desktop), mínimo 4 vCPU y 8 GB de RAM, ~20 GB de disco libre y salida a internet. No hace falta GPU, ni abrir puertos de entrada, ni ningún token de Hugging Face.

```bash
git clone https://github.com/Stiven-Andres/reto-infra-agent.git
cd reto-infra-agent
cp .env.example .env        # se puede dejar tal cual: el token de Telegram es opcional
docker compose up -d --build
docker compose logs -f bot  # listo cuando aparece "modo sin Telegram" (sin token) o "Bot iniciado con long polling" (con token)
docker compose exec bot python -m agente.cli "¿Qué es el teorema CAP?" "¿Cuántos minutos al mes permite un SLA de 99,95 %?"
```

- **No hace falta crear un bot de Telegram para evaluar el agente.** Sin `TELEGRAM_BOT_TOKEN`, el contenedor del bot queda en *modo sin Telegram*: el RAG, la herramienta, la lógica de decisión y el modelo ajustado funcionan igual, y se prueban con `agente.cli`. El comando imprime la decisión, los fragmentos o la herramienta usada, la latencia y la respuesta, y registra la traza.
- **Canal de Telegram:** el bot del autor está desplegado en el VPS y se puede probar directamente. Para conectar Telegram en otro servidor, hay que poner en `.env` el token de un bot propio (creado con @BotFather) y ejecutar `docker compose up -d bot`. No sirve el token del autor: Telegram solo deja a un servidor escuchar cada bot, y si dos lo usan se quitan los mensajes. En ese caso el log lo indica en español ("este token ya está en uso en otro servidor").
- El repositorio ya trae el corpus (`corpus/`) y el índice (`chroma_data/`). En el primer arranque, Docker Compose descarga la imagen de Ollama, el modelo base `qwen3:1.7b` y el GGUF del modelo ajustado (1,1 GB, servicio `preparar`, que verifica su SHA-256), registra los dos modelos en Ollama y luego arranca el bot. El bot descarga el modelo de embeddings la primera vez. En una conexión rápida, los modelos quedan listos en unos 2 min (medido con un clon limpio); el tiempo total depende de la conexión.
- La primera respuesta tarda unos 10–20 s más mientras Ollama carga el modelo en memoria.

## Cómo reproducir

Comandos en el orden en que se ejecutaron. Los pasos 1 a 5 se hacen en el equipo de desarrollo (Windows, Python 3.13) y el 7 en el VPS. Cada script explica su uso al inicio del archivo.

**1. Entorno y secretos**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # llenar TELEGRAM_BOT_TOKEN
```

**2. Corpus** (lista completa de fuentes en `corpus/sources.md`)

```powershell
.\.venv\Scripts\python.exe scripts/download_corpus.py
```

- Descarga las fuentes públicas a `corpus/publico/` y registra el SHA-256 de cada archivo. La fuente P2 (CISA) rechaza descargas automáticas: se descarga a mano desde la URL del manifiesto.
- Las diapositivas del curso (C1–C4, C6) y las fuentes públicas ya están en el repositorio (`corpus/curso/`, `corpus/publico/`). El script solo hace falta para los tres artículos de IEEE/ACM (P13–P15), que no se redistribuyen en el repositorio, o para verificar el SHA-256 de todo el corpus.

**3. Índice y evaluación de la recuperación**

```powershell
.\.venv\Scripts\python.exe -m ingesta.indexar
.\.venv\Scripts\python.exe -m eval.verificar_eval
.\.venv\Scripts\python.exe -m eval.recall_at_k
.\.venv\Scripts\python.exe -m eval.calibrar_umbral
```

El índice queda en `chroma_data/` (~13 min en CPU). El primer uso descarga el modelo de embeddings a `models/`.

**4. Dataset de entrenamiento**

```powershell
.\.venv\Scripts\python.exe -m dataset.construir_entradas
.\.venv\Scripts\python.exe -m dataset.ensamblar
.\.venv\Scripts\python.exe -m dataset.verificar_separacion
```

Las respuestas RAG están escritas a mano en `data/dataset/respuestas/`; el ensamblador las une con las entradas, las valida y escribe `data/dataset/train.jsonl`.

**5. Fine-tuning** (Google Colab con GPU T4)

```powershell
.\.venv\Scripts\python.exe -m training.construir_notebook
```

Subir `training/finetune_qwen3_colab.ipynb` a Colab, subir `data/dataset/train.jsonl` cuando el cuaderno lo pida, guardar `HF_TOKEN` (con permiso de escritura) en los Secrets de Colab y ejecutar todas las celdas. El cuaderno verifica el SHA-256 del dataset y el enmascaramiento, entrena, guarda la evidencia y sube el GGUF al repositorio de Hugging Face (público desde la entrega, para que Docker Compose lo descargue sin token).

**6. Tests**

```powershell
.\.venv\Scripts\python.exe -m pytest tests/
```

**7. Despliegue en el VPS** (Ubuntu 24.04 con Docker Engine y el plugin Compose instalados)

Igual que el [despliegue rápido](#despliegue-rápido-evaluación): `git clone`, `.env` con el token del bot y `docker compose up -d --build`. El servicio `preparar` descarga el GGUF y da las carpetas montadas al usuario sin privilegios del bot (uid 1000).

Evaluaciones en el VPS, con el stack levantado. La imagen del bot no incluye `eval/` ni `data/`, así que se copian al contenedor solo para medir:

```bash
docker compose cp eval bot:/app/ && docker compose cp data bot:/app/
docker compose exec bot python -m eval.verificar_plantilla reto-infra-base reto-infra-ajustado
docker compose exec bot python -m eval.comparacion preparar --dir /tmp/comparacion
docker compose exec bot python -m eval.comparacion ejecutar --modelo reto-infra-base --dir /tmp/comparacion
docker compose exec bot python -m eval.comparacion ejecutar --modelo reto-infra-ajustado --dir /tmp/comparacion
docker compose cp bot:/tmp/comparacion ./comparacion   # luego se copia a data/comparacion/ del repositorio
```

La puntuación se calcula en el equipo de desarrollo: `python -m eval.comparacion puntuar`.

**8. Trazas**

```powershell
scp -i ~/.ssh/<llave>.pem ubuntu@<IP_DEL_VPS>:~/reto-infra-agent/trazas/trazas.jsonl trazas/trazas_vps.jsonl
.\.venv\Scripts\python.exe scripts/consolidar_trazas.py
```

## Índice de evidencias

| Entregable | Dónde está |
|---|---|
| Repositorio sin secretos | Solo se versiona `.env.example`; `.env` está en `.gitignore`. Captura: [`github_repo.png`](docs/evidencias/github_repo.png) |
| Corpus y lista de fuentes | `corpus/sources.md`, `corpus/manifest.json` |
| Evaluación de la recuperación (recall@k) | [Resultados de recuperación](#resultados-de-recuperación), `eval/results/` |
| Trazas de ≥ 10 conversaciones, con una decisión incorrecta y su corrección | [`trazas/conversaciones.md`](trazas/conversaciones.md), [Trazas de conversaciones](#trazas-de-conversaciones), [Decisión incorrecta y su corrección](#decisión-incorrecta-y-su-corrección) |
| Dataset de entrenamiento (≥ 100) | `data/dataset/train.jsonl` (160 ejemplos), [Dataset de entrenamiento](#dataset-de-entrenamiento-y-separación-de-datos) |
| Evidencia del fine-tuning | `training/`, `training/evidencia_entrenamiento/`, [`hf_repo.png`](docs/evidencias/hf_repo.png) |
| Criterio de comparación escrito antes de medir | `docs/criterio_comparacion.md` (commit `1216681`) |
| Tabla de comparación base vs ajustado | [Comparación](#comparación-modelo-base-vs-modelo-ajustado), `eval/results/comparacion_modelos.md` |
| Informe de latencia con specs del VPS | [Informe de latencia](#informe-de-latencia) |
| Evidencia de RAG, herramienta y Telegram | Capturas `docs/evidencias/telegram_*.webp` |
| Evidencia del VPS con Docker Compose | `docs/evidencias/aws_instancia.png`, `aws_grupo_seguridad.png`, `vps_compose.png` |

## Decisiones de diseño

| Decisión | Elección | Justificación |
|---|---|---|
| Herramienta propia | Calculadora de disponibilidad y SLA | Fórmulas propias y verificables con tests exactos (serie, paralelo, downtime permitido, cumplimiento de SLA); casos límite claros; se relaciona con documentos del corpus sobre SLO/SLA. |
| Núcleo del corpus | Presentaciones del curso, incluidas en `corpus/curso/` | Cubren exactamente los temas de la asignatura y permiten citar por diapositiva. Se incluyen en el repositorio porque la evaluación pide que queden los documentos usados. |
| Complemento del corpus | Fuentes primarias públicas: las citadas en clase, RFC de seguridad, el libro de SRE de Google y artículos sobre CAP/PACELC | Son verificables y de acceso libre, y amplían los temas de las diapositivas con la fuente original. |
| Almacenamiento de fuentes públicas | Incluidas en `corpus/publico/`, salvo los tres artículos de IEEE/ACM (P13–P15); `scripts/download_corpus.py` + `corpus/manifest.json` los descargan y registran el SHA-256 de cada archivo | Los artículos tienen derechos de las editoriales y el repositorio es público, así que no se redistribuyen. Sus fragmentos sí están en el índice (`chroma_data/`), por lo que el agente funciona sin descargarlos. |
| Versión de TLS 1.3 | RFC 9846 en lugar del RFC 8446 | El RFC 8446 quedó obsoleto en julio de 2026. |
| Texto de diapositivas en imagen | Transcripción manual revisada por el autor, en lugar de OCR | Son 24 imágenes con diseño (columnas, diagramas) donde el OCR produce texto desordenado. La transcripción literal es fiel y verificable. |
| Modelo de embeddings | **`google/embeddinggemma-300m`**, local vía fastembed (ONNX, sin PyTorch), con los prefijos de consulta y documento que documenta el modelo | Mejor recall@4 medido (18/18 frente a 10/18 de mpnet) y menos RAM (~545 MB frente a ~1.380 MB); ver [Resultados de recuperación](#resultados-de-recuperación). Licencia: *Gemma Terms of Use* de Google (no es Apache 2.0). Los candidatos tenían que ser multilingües (pregunta en español, corpus en español e inglés) y admitir fragmentos de ~800 caracteres. `paraphrase-multilingual-MiniLM-L12-v2` se descartó antes de medir porque trunca a 128 tokens y cortaría los fragmentos. |
| Qwen3-Embedding-0.6B (cuantizado) | **Descartado** sin completar la medición | Ocupó ~5 GB de RAM al indexar y, tras 2 h 45 min, solo llevaba el 68 % del corpus (1.344/1.974 fragmentos), frente a 13 min de `embeddinggemma-300m`. En un VPS de 8 GB sin GPU, que además aloja el modelo generador, no es viable reindexar cada vez que cambie el corpus. El enunciado no exige ningún modelo de embeddings en particular. |
| Búsqueda vectorial exacta | Similitud coseno contra todos los fragmentos (NumPy) en lugar del índice aproximado HNSW de Chroma | Con el índice HNSW, la misma evaluación dio 9/18 y 10/18 en dos corridas. Con ~2.000 fragmentos la búsqueda exacta cuesta milisegundos y hace la evaluación reproducible. Chroma queda como almacenamiento persistente. |
| Búsqueda híbrida | BM25 implementado a mano + fusión por Reciprocal Rank Fusion (K = 60) | Se implementó para recuperar términos técnicos cortos ("L4", "RBAC", "SIM swapping") que la búsqueda semántica diluía. Con mpnet subió el recall@4 de 10/18 a 15/18. Con gemma bajó de 18/18 a 17/18, porque BM25 sobrepondera la palabra "Terraform" en la pregunta E14. **El agente usa búsqueda solo vectorial con gemma.** BM25 queda disponible con `RETRIEVAL_MODE=hibrido`. |
| Base vectorial | Chroma embebida y persistente (`chroma_data/`), distancia coseno | No necesita un servidor aparte y guarda los metadatos de cita junto a cada fragmento. |
| Unidad de cita y fragmentación | Diapositiva, página, sección de RFC o sección web; fragmentos de ~800 caracteres con 150 de solapamiento que no cruzan secciones | Cada fragmento conserva una única cita exacta. El solapamiento evita partir una idea entre dos fragmentos. |
| Conjunto de evaluación | 18 preguntas (~70 % del material del curso, ~30 % de fuentes públicas), k = 4; 10 preguntas de comparación (5 RAG, 3 herramienta, 2 directas) distintas de las anteriores | Cada respuesta esperada se verifica automáticamente contra el texto del corpus (`eval/verificar_eval.py`). Ambos archivos se congelan con un commit antes de crear el dataset de entrenamiento, para evitar la fuga de datos. |
| Convención de la herramienta | Año = 8760 h, mes = 730 h | Es la convención de las diapositivas del curso (99,9 % → ~8,7 h/año, ~43,8 min/mes). |
| Operaciones de la herramienta | Serie, paralelo, downtime permitido, disponibilidad desde MTTF/MTTR y cumplimiento de SLA (`herramientas/sla.py`) | Cubren las fórmulas de la diapositiva C2 y las tres preguntas de herramienta del conjunto de comparación. Cada resultado incluye la fórmula aplicada, para que el modelo pueda explicar el cálculo. |
| Formato de entrada de la herramienta | Disponibilidades siempre en porcentaje (0 < x ≤ 100) | Evita la ambigüedad entre "1" como 1 % o como 100 %. El clasificador extrae el número tal como lo escribe el usuario. |
| Validación y errores | Se rechazan valores no numéricos, booleanos, NaN o infinitos, fuera de rango, listas vacías, más de 50 componentes, MTTF ≤ 0, MTTR < 0, caída negativa o mayor que el periodo y periodos desconocidos. `ejecutar()` nunca lanza una excepción: devuelve `{"error": ...}` con un mensaje en español | El agente puede mostrarle al usuario qué dato corregir en lugar de fallar. El cumplimiento se compara en minutos con una tolerancia mínima, porque en punto flotante 99,9/100 ≠ 0,999 y una caída justo en el límite daba "no cumple" (lo detectó un test). |
| Clasificador | Reglas escritas a mano (`agente/clasificador.py`), sin LLM | Costo 0, determinista, responde en milisegundos y se puede explicar línea por línea. Cuando una redacción no la capta ninguna regla, se agrega una regla y queda registrado en las trazas. Si las reglas se quedan cortas, se puede pasar a un esquema híbrido (reglas + LLM por API) sin cambiar el loop. |
| Orden de las reglas | 1) TOOL, 2) DIRECT, 3) RAG por defecto | TOOL va primero para que "Hola, ¿cuánto downtime permite 99,9 %?" no se trate como saludo. Un saludo solo es DIRECT si no trae otra pregunta ("Hola, ¿qué es CAP?" va a RAG). La herramienta solo se usa si la pregunta trae números: "¿Qué es el SLA compuesto?" va a RAG. |
| Fuera de alcance | Segundo filtro en el loop: si la similitud coseno del mejor fragmento es menor que 0,37, se responde que está fuera de la especialidad, sin citar | Las reglas no pueden enumerar todos los temas ajenos. Umbral calibrado con `eval/calibrar_umbral.py`: preguntas del dominio con similitud ≥ 0,442 y preguntas fuera de tema (lista propia, distinta del conjunto de comparación) ≤ 0,296; se usa el punto medio. La traza registra la corrección de `rag` a `fuera_de_alcance`. |
| Generador inyectable | El loop recibe la función `generar(tipo, pregunta, contexto)` | En producción será el modelo servido por Ollama; en los tests es una plantilla determinista, así el loop se prueba sin cargar modelos. |
| Varias llamadas a la herramienta | Una decisión puede traer una lista de cálculos: "¿cuántas horas permite 99,9 % y 99,8 %?" ejecuta la calculadora una vez por SLA | Corrección de una decisión incorrecta observada en Telegram (ver [Decisión incorrecta y su corrección](#decisión-incorrecta-y-su-corrección)). |
| Porcentajes sin "%" | Un decimal sin signo ("99,8") cuenta como porcentaje si la pregunta ya trae uno con "%" o si habla de SLA o disponibilidad | Corrige los dos casos observados sin confundir enteros sueltos ("3 réplicas") con porcentajes. |
| Memoria de conversación | Mínima: se recuerda solo la última operación de cálculo de cada chat, en RAM. Si llega un mensaje corto (≤ 8 palabras) con números y las reglas lo mandan a RAG, se repite esa operación (regla `tool.seguimiento`). Hoy aplica a la caída permitida | Las preguntas de seguimiento ("Y uno de 99,7?") se perdían porque cada mensaje se procesaba solo. Un alcance acotado es fácil de explicar y de probar. Se pierde al reiniciar el bot y no guarda el texto de los mensajes. **Limitación declarada:** no aplica a preguntas de contenido. "¿Y cuál es la diferencia entre ambos?" después de preguntar por RBAC y ABAC se trata sola, cae bajo el umbral de relevancia y se responde como fuera de alcance (traza `6b9cc671d4ec`). Las preguntas de contenido deben escribirse completas; la misma pregunta escrita completa recupera la fuente correcta (traza `8af0e2e4c58d`). Se evaluó reformular con la pregunta anterior y se decidió no hacerlo. |
| Canal | Telegram con python-telegram-bot y long polling; "escribiendo…" reenviado cada 4 s; el agente corre en un hilo aparte | Long polling no necesita dominio, IP pública ni HTTPS. Telegram muestra "escribiendo…" solo unos 5 s por envío, y en CPU la respuesta puede tardar decenas de segundos. |
| Mensajes editados | El bot solo procesa mensajes nuevos; las ediciones se ignoran. Hay un manejador de errores que registra las excepciones sin detener el bot | Al editar un mensaje, Telegram envía una actualización sin `update.message` y el bot registraba un `AttributeError`. |
| Privacidad en las trazas | El chat se registra como seudónimo (`tg-` + SHA-256 truncado), no con el ID de Telegram; no se registran las peticiones HTTP del cliente | Las trazas son un entregable. Además, la URL de la API de Telegram incluye el token del bot. |
| Contenerización | Docker Compose con cinco servicios (`ollama`, `bot`, y `descargar-modelo`, `preparar` y `crear-modelos`, que corren una sola vez), versión de Ollama fija, datos montados como volúmenes y usuario sin privilegios | Se prueba igual en el equipo de desarrollo y en el VPS. La versión fija es la misma con la que se midió la latencia. La imagen del bot pesa ~1 GB porque no incluye índices ni modelos, así que se pueden actualizar sin reconstruirla. |
| Tamaño del modelo generador | **`qwen3:1.7b`** (Qwen3-1.7B) para el fine-tuning y para producción | Medido en el VPS (`eval/results/latencia_vps_modelos_base.md`): 22,2 s de promedio frente a 54,4 s del 4B Instruct (RAG de 25–33 s frente a 73–94 s), y 1,9 GB de RAM frente a 3,6 GB. El 4B formatea mejor sin entrenar, pero el formato es justo lo que corrige el fine-tuning, y el enunciado indica que usar un modelo menor no penaliza. |
| VPS | AWS EC2 `c7i.xlarge` (4 vCPU, 8 GiB, CPU no burstable), Ubuntu 24.04 LTS, 64 GB gp3, us-east-1. VPC propia con una sola subred pública, sin NAT gateway; el grupo de seguridad solo admite SSH desde la IP del autor | Cumple el mínimo del enunciado (4 vCPU, 8 GB). Se usó el crédito de cuenta nueva de AWS: el plan gratuito solo permite instancias de hasta 2 vCPU, por lo que fue necesario pasar al plan de pago (los créditos siguen aplicando). Sin NAT gateway para no pagar por hora un recurso innecesario. El bot no necesita puertos de entrada porque usa long polling. |
| Familia del modelo generador | **Qwen3** | Es de solo texto, tiene soporte de fine-tuning en Unsloth y está en la biblioteca de Ollama. Se descartó **Qwen3.5** (2B/4B), aunque es más nuevo: es multimodal, la documentación de Unsloth advierte que sus GGUF no funcionan en Ollama por los archivos de visión separados y no recomienda QLoRA, y Hugging Face lista el 4B con "5B params", lo que podría salirse del rango 1B–4B del enunciado. |
| Variante sin razonamiento | `qwen3:1.7b` con `think: false`, o `qwen3:4b-instruct` (Instruct-2507) | La etiqueta `qwen3:4b` apunta a la variante **Thinking-2507**, que razona siempre: escribió su razonamiento en inglés, agotó el límite de tokens y dejó respuestas cortadas. El 1.7B (Qwen3 original) sí permite desactivar el razonamiento. Para el 4B hay que usar la variante Instruct. |
| Prompt de sistema | Congelado en `agente/prompt.py`; una regla de formato por tipo de consulta (rag, herramienta, directo, fuera_de_alcance) | Debe ser idéntico en producción, en el dataset de entrenamiento y en las dos versiones de la comparación. |
| Parámetros de generación | Temperatura 0,2 · máximo 400 tokens de salida · contexto de 4096 | Importa el formato, no la creatividad; el tope de salida limita la latencia en CPU; el contexto alcanza para el prompt, 4 fragmentos y la pregunta. |
| Servidor de inferencia | Ollama en Docker (imagen oficial `ollama/ollama`, 8,55 GB porque incluye librerías de GPU) | Es igual a como correrá en producción con Docker Compose. Hay que tener en cuenta el tamaño de la imagen en el disco del VPS. |
| Fuente para IaC | Documentación oficial de Terraform en lugar de la presentación externa de IaC | La presentación contiene datos desactualizados (licencia MPL 2.0, archivo `terraform.state`). El RAG respondería con ellos como si fueran ciertos. |

## Dataset de entrenamiento y separación de datos

`data/dataset/train.jsonl`: **160 ejemplos** en el formato exacto de producción (prompt de sistema congelado + mensaje con `TIPO` + fragmentos o resultado de la herramienta + pregunta).

| Tipo | Ejemplos | Entrada | Respuesta ideal |
|---|---|---|---|
| RAG con cita | 80 | Los 4 fragmentos que recupera el recuperador real | Redactada a partir de esos fragmentos: solo información presente en ellos, citas `[n]` y "Fuentes:" con título y ubicación. En 1 caso la búsqueda no trajo la información, así que la respuesta es "No encontré…" |
| RAG sin respuesta | 24 | Pregunta con los fragmentos de la pregunta RAG menos parecida (similitud 0,02–0,10) | "No encontré esa información en el material disponible." |
| Herramienta | 36 | Clasificador y calculadora reales, de las 5 operaciones, incluidas 4 entradas inválidas | Generada por `dataset/plantilla_herramienta.py` a partir del resultado real: resultado con unidades, fórmula, y qué corregir si hay error |
| Directo | 10 | Saludos y agradecimientos | Redactada |
| Fuera de alcance | 10 | Temas ajenos | Redactada |

Construcción: `python -m dataset.construir_entradas` → `python -m dataset.ensamblar`. El ensamblador valida cada ejemplo: toda cita `[n]` existe, cada línea de "Fuentes" coincide con el título y la ubicación del fragmento, las citas del texto y de "Fuentes" coinciden, los ejemplos sin fuentes no llevan citas, y ninguna respuesta pasa de 200 palabras.

### Declaración de separación entre entrenamiento y evaluación

1. **Orden temporal:** las 18 preguntas de evaluación (`data/eval_questions.json`) y las 10 de comparación (`data/comparison_questions.json`) se congelaron en un commit **anterior** a la creación del dataset.
2. **Coincidencia literal:** se compara el texto normalizado (minúsculas, sin tildes ni signos) de cada pregunta de entrenamiento con las 28 congeladas. Resultado: 0 coincidencias.
3. **Reformulaciones:** similitud coseno con el mismo modelo de embeddings del RAG (`dataset/verificar_separacion.py`, detalle en `data/dataset/separacion.csv`). Toda pareja con similitud ≥ 0,85 se revisa a mano. Además se revisaron a mano las 15 parejas más parecidas, aunque estuvieran por debajo del umbral.
4. **Preguntas reemplazadas** durante la revisión: una superaba el umbral (Zero Trust según NIST, 0,863, frente a E17). Además, por reformular o responderse con el mismo contenido que una pregunta congelada, se reemplazaron 5 de RAG (frente a E02, E13, Q03 y Q05), las preguntas sobre capacidades del agente (frente a Q09), una de fuera de alcance (frente a Q10) y 2 de herramienta que repetían los números de Q06 y Q07.
5. **Resultado final:** similitud máxima de 0,810, entre una pregunta de herramienta y Q07. Comparten la operación (caída permitida) pero no los valores, y el conjunto de comparación mide el formato de la respuesta, no el resultado numérico.

## Fine-tuning y despliegue del modelo ajustado

| | |
|---|---|
| Modelo base | Qwen3-1.7B (Apache 2.0), cargado como `unsloth/Qwen3-1.7B` |
| Método | QLoRA: modelo base en 4 bits, LoRA con r = 16 y alpha = 16 sobre q/k/v/o/gate/up/down; 17,4 M de 1.738 M parámetros entrenables (1,0 %) |
| Entrenamiento | Google Colab, GPU Tesla T4. 144 ejemplos de entrenamiento y 16 de validación (90/10 estratificado por tipo). 3 épocas, 54 pasos, lr 2e-4, lote efectivo 8, adamw_8bit, sin packing. **4,7 min** |
| Pérdida | Entrenamiento 1,571 → **0,456**; validación 1,192 → **0,597**, siempre decreciente (sin sobreajuste) |
| Enmascaramiento | La pérdida solo se calcula sobre la respuesta del asistente, verificado en el notebook antes de entrenar |
| Integridad | SHA-256 del dataset en Colab = el de `data/dataset/train.jsonl` (`8c46b0f3…a9ad6463`). GGUF `qwen3-1.7b-reto-infra.Q4_K_M.gguf`: 1.107.409.312 bytes, SHA-256 `64781ad0…407138d3` (idéntico en Colab, Hugging Face y el VPS) |
| Evidencia | `training/finetune_qwen3_colab.ipynb` (generado por `training/construir_notebook.py`), `training/evidencia_entrenamiento/evidencia/` (curva de pérdida, historial, configuración, prueba rápida) y la configuración del adaptador en `training/evidencia_entrenamiento/adaptador_lora/` (los pesos del adaptador, de 70 MB, están en Hugging Face) |
| Artefactos | Repositorio público de Hugging Face `StivenPaloma/qwen3-1.7b-reto-infra-gguf` (GGUF, adaptador LoRA, evidencia). Captura: [`hf_repo.png`](docs/evidencias/hf_repo.png) |

**Despliegue en el VPS:**
1. El servicio `preparar` de Docker Compose (`scripts/preparar.py`) descarga el GGUF de Hugging Face si falta y verifica su tamaño y su SHA-256. Durante el desarrollo, cuando el repositorio de Hugging Face era privado, la descarga usó un token de **solo lectura**, que se eliminó del VPS después.
2. El servicio `crear-modelos` de Docker Compose registra dos modelos con **la misma plantilla explícita** (`training/plantilla.py`, Modelfiles en `training/`):
   - `reto-infra-base`: `qwen3:1.7b` + plantilla;
   - `reto-infra-ajustado`: el GGUF del fine-tuning + plantilla.
   Así, en la comparación solo cambian los pesos. Los dos son Q4_K_M.
3. `GENERATOR_MODEL=reto-infra-ajustado` en el `.env` del VPS.

**Verificación de la plantilla** (`python -m eval.verificar_plantilla reto-infra-base reto-infra-ajustado`): se compara la salida de `/api/chat` (plantilla del Modelfile) con la de `/api/generate` en modo raw con el texto armado exactamente como en el entrenamiento, con temperatura 0. Las salidas coinciden en los dos modelos y el texto mide lo mismo (453 tokens). **Hallazgo:** si no se envía `think: false`, Ollama reconoce a Qwen3 como modelo con razonamiento e ignora el bloque `<think></think>` vacío de la plantilla (449 tokens en lugar de 453), y el modelo se pone a razonar en inglés. Por eso el generador envía siempre `think: false`.

## Comparación: modelo base vs modelo ajustado

- **Criterio:** `docs/criterio_comparacion.md`, congelado en el commit `1216681` (2026-11-30 14:56) **antes** de generar cualquier respuesta. Mide formato, estructura, uso correcto de la herramienta y citación de fuentes, no conocimiento factual. Son 3 dimensiones de 0 a 2 puntos por pregunta, 60 puntos en total, con puntuación automática (`eval/comparacion.py`, probada con `tests/test_comparacion.py`).
- **Condiciones:** las mismas 10 preguntas (`data/comparison_questions.json`), el mismo prompt de sistema, **los mismos fragmentos y resultados de herramienta** (armados una sola vez en `data/comparacion/entradas.json`), los mismos parámetros (temperatura 0,2, semilla 42, `think: false`), la misma plantilla y la misma cuantización (Q4_K_M), en el mismo VPS con un modelo cargado a la vez. Solo cambian los pesos.

| Tipo | Preguntas | Base | **Ajustado** |
|---|---|---|---|
| RAG | 5 | 20/30 | **28/30** |
| Herramienta | 3 | 10/18 | **15/18** |
| Directa | 1 | 3/6 | **6/6** |
| Fuera de alcance | 1 | 6/6 | **6/6** |
| **Total** | 10 | **39/60 (65 %)** | **55/60 (92 %)** |

**Lo que corrigió el fine-tuning:**
- **Citas en el texto (R1):** el base no citó en 3 de las 5 preguntas RAG; el ajustado citó en las 5.
- **"Fuentes" con título y ubicación (R2):** el base escribió "Fuentes: [1], [2], [3]" sin títulos; el ajustado listó título y ubicación exactos en 3 de 5, y en las otras 2 tuvo un error menor (una línea repetida, una fuente listada sin citar).
- **Herramienta:** el base usó LaTeX, copió JSON crudo e **inventó una cifra** (Q07: 5,04 min/mes, frente a 21,9); el ajustado presentó las tres cifras correctas, con la fórmula y sus valores.
- **Respuesta directa:** el base agregó "Fuentes" a un saludo; el ajustado no.

**Lo que no corrigió:**
- El ajustado sigue agregando "Fuentes: [1] calculadora…" en las respuestas de herramienta (H3 = 1 en las tres), aunque ningún ejemplo de herramienta del dataset lo hace.
- En una prueba previa en producción, el ajustado presentó una vez la cifra de otro periodo (525,6 min, que es el valor anual, como si fuera mensual). Un modelo de 1.7B puede elegir mal entre los cuatro periodos del resultado de la calculadora. Se corrigió en el agente, sin reentrenar (ver «Tercer caso» en [Decisión incorrecta y su corrección](#decisión-incorrecta-y-su-corrección)); esta comparación se midió antes de ese cambio y queda como estaba.

Resultado completo, con las 20 respuestas: `eval/results/comparacion_modelos.md`. Reproducible con `python -m eval.comparacion preparar | ejecutar --modelo … | puntuar`.

## Informe de latencia

Medido en el VPS de producción: AWS EC2 `c7i.xlarge` (4 vCPU Intel Xeon Platinum 8488C, 7,6 GiB de RAM, sin GPU), Ubuntu 24.04, Ollama 0.40.19 en Docker, Q4_K_M, contexto 4096, máximo 400 tokens de salida. Se usan las 10 preguntas de comparación y se mide la duración total de la generación que informa Ollama.

| Modelo | Latencia promedio | Mínima | Máxima | Tokens de salida (promedio) | Carga del modelo en memoria |
|---|---|---|---|---|---|
| reto-infra-base | 16,8 s | 8,2 s | 25,1 s | 115 | 13,6 s |
| **reto-infra-ajustado** | **15,3 s** | 5,5 s | 26,8 s | 103 | 8,3 s |

- La recuperación (embeddings + búsqueda) suma menos de 0,5 s; el resto es generación en CPU.
- La carga del modelo en memoria ocurre solo en la primera petición, porque Ollama lo mantiene cargado 24 h (`OLLAMA_KEEP_ALIVE`). No se usa un endpoint con escalado a cero, así que no hay arranque en frío de ese tipo.
- El ajustado es algo más rápido porque escribe respuestas más cortas y directas: 103 tokens de promedio frente a 115.

**Evidencia del VPS:**

| Captura | Qué muestra |
|---|---|
| [`aws_instancia.png`](docs/evidencias/aws_instancia.png) | Instancia `vm-reto-infra`: tipo `c7i.xlarge`, en ejecución, 3/3 comprobaciones de estado, zona us-east-1a, IP privada 10.0.0.197 dentro de la VPC propia |
| [`aws_grupo_seguridad.png`](docs/evidencias/aws_grupo_seguridad.png) | Grupo de seguridad `reto-infra-sg`: una sola regla de entrada (SSH, TCP 22, solo desde la IP del autor) y una de salida. No hay puertos de entrada para el bot porque usa long polling. El ID de la cuenta de AWS está tapado |
| [`vps_compose.png`](docs/evidencias/vps_compose.png) | `docker compose ps`: contenedores `bot` y `ollama` (0.40.19, *healthy*) en ejecución; `11434/tcp` solo está expuesto dentro de la red de Docker, no publicado en el host. `ollama list`: `reto-infra-ajustado` (1,1 GB, el GGUF del fine-tuning), `reto-infra-base` y `qwen3:1.7b`. `docker stats`: bot 1,26 GiB y Ollama 3,41 GiB de 7,59 GiB |

## Levantar con Docker Compose

Requisitos en el host: Docker con Compose y el archivo `.env` (ver `.env.example`). El índice (`chroma_data/`) viene en el repositorio; el GGUF y el modelo de embeddings se descargan en el primer arranque. Pasos completos en [Despliegue rápido](#despliegue-rápido-evaluación).

```powershell
docker compose up -d --build
docker compose logs -f bot
```

| Servicio | Imagen | Función |
|---|---|---|
| `ollama` | `ollama/ollama:0.40.19` | Sirve el modelo generador. No publica puertos: solo es accesible dentro de la red de Docker. Mantiene el modelo cargado 24 h (`OLLAMA_KEEP_ALIVE`) |
| `descargar-modelo` | `ollama/ollama:0.40.19` | Servicio de un solo uso: descarga `qwen3:1.7b` (modelo base) si aún no está en el volumen y termina |
| `preparar` | `python:3.13-slim` | Servicio de un solo uso: descarga y verifica el GGUF del modelo ajustado en `models/gguf/` si falta, y da `models/`, `trazas/` y `chroma_data/` al uid 1000 |
| `crear-modelos` | `ollama/ollama:0.40.19` | Servicio de un solo uso: registra `reto-infra-base` y `reto-infra-ajustado` con los Modelfiles de `training/` |
| `bot` | `reto-infra-agent` (este Dockerfile, ~1,07 GB) | Agente, RAG, herramienta y bot de Telegram. Arranca cuando los dos modelos ya están registrados |

- Los datos pesados no van en la imagen: `chroma_data/`, `models/` y `trazas/` se montan como volúmenes, y los modelos de Ollama viven en el volumen `ollama_modelos`.
- El contenedor del bot corre con un usuario sin privilegios (uid 1000). El servicio `preparar` le da esas carpetas del host, así que no hace falta `chown` a mano.
- Medido en el equipo de desarrollo con `qwen3:1.7b`: RAM del bot ~1,24 GB y de Ollama ~2,2 GB, unos 3,5 GB en total. La primera petición tarda unos 20 s más porque carga el modelo en memoria.

## Lógica de decisión

```
pregunta ─► clasificar() ─┬─ tool ───► calculadora SLA ──────────────────────┐
                          ├─ rag ────► recuperar 4 fragmentos ─┬─ relevantes ─┤
                          │                                    └─ similitud < 0,37 ─► fuera de alcance
                          └─ direct ─────────────────────────────────────────┤
                                                                              ▼
                                          generar(tipo, pregunta, contexto) ─► respuesta + traza JSONL
```

- Código: `agente/clasificador.py` (reglas) y `agente/agente.py` (loop).
- Cada traza registra la pregunta, la clasificación y la regla que se disparó, la operación y los argumentos de la herramienta, los fragmentos recuperados con su similitud, la corrección por umbral si la hubo, la latencia por etapa y la respuesta.
- Prueba desde la terminal: `python -m agente.cli "¿Qué es el teorema CAP?"`.
- Bot de Telegram en local (requiere `TELEGRAM_BOT_TOKEN` en `.env` y Ollama corriendo): `python -m bot.telegram_bot`.

## Trazas de conversaciones

- Archivos: `trazas/trazas.jsonl` (pruebas en Telegram con el bot en el equipo de desarrollo) y `trazas/trazas_vps.jsonl` (copia de las trazas del VPS).
- Documento entregable: [`trazas/conversaciones.md`](trazas/conversaciones.md), generado con `python scripts/consolidar_trazas.py`. Hay **30 mensajes agrupados en 24 conversaciones**: 9 del equipo de desarrollo y 15 del VPS, de las cuales 13 son con el modelo ajustado.
- Regla de agrupación (en el script, reproducible): cada pregunta inicia una conversación, salvo los seguimientos. Cuenta como seguimiento un mensaje con la regla `tool.seguimiento`, o un mensaje corto que empieza con "Y…", enviado a menos de 2 minutos de la respuesta anterior en el mismo chat. Desde la incorporación de `/nueva`, el identificador de conversación de la traza cambia con ese comando.
- Modelo que respondió: desde 2026-11-30 21:55 UTC lo registra la traza (campo `modelo`). En las trazas anteriores se deduce de la hora del despliegue del modelo ajustado (2026-11-30 19:34 UTC).
- Cobertura: las tres rutas (`rag`, `tool`, `direct`), la corrección por umbral a `fuera_de_alcance`, las cinco operaciones de la calculadora, el seguimiento con memoria y los dos pares de decisión incorrecta y su corrección (sección siguiente).

**Seguimiento con memoria en el VPS (conversación 21):**

| Mensaje | Decisión | Resultado de la herramienta | Respuesta del modelo ajustado |
|---|---|---|---|
| "Cuantos minutos al mes permite un SLA S 99,5?" (traza `78a157f88b56`) | `tool.downtime_permitido`, `sla = 99.5` | 219 min/mes, 2.628 min/año | "2628 minutos al año o 3,65 h al mes": cifras correctas, pero no dio los minutos al mes que se pidieron |
| "Y uno de 99,9?" (traza `701b07bc4a2e`) | `tool.seguimiento`, `sla = 99.9` | 43,8 min/mes, 525,6 min/año | "0,73 h [al mes] y 8,76 h al año": cifras correctas, con una redacción confusa ("0,1 % en el mes") |

La decisión del agente fue correcta en los dos mensajes. Los fallos son de redacción del modelo ajustado: no siempre responde en la unidad pedida. Esto coincide con los errores de formato que se vieron en la comparación.

**Evidencia del canal (capturas de Telegram con el bot del VPS y el modelo ajustado):**

| Captura | Qué muestra | Trazas |
|---|---|---|
| [`telegram_1_rag.webp`](docs/evidencias/telegram_1_rag.webp) | RAG con cita [1] en el texto y "Fuentes" con título y diapositiva | `99e4b3da1a98` |
| [`telegram_2_seguimiento_y_serie.webp`](docs/evidencias/telegram_2_seguimiento_y_serie.webp) | Seguimiento con memoria (99,5 % → "Y uno de 99,9?"), `/nueva` y herramienta en serie (99,3906 %, correcto) | `78a157f88b56`, `701b07bc4a2e`, `b90b5d74cb88` |
| [`telegram_3_dos_sla_y_seguimiento.webp`](docs/evidencias/telegram_3_dos_sla_y_seguimiento.webp) | La pregunta del primer par de corrección, ya en producción: dos llamadas a la herramienta (8,76 h y 17,52 h, correctas), y luego el seguimiento "Y uno de 99,7?" | `e5a0760d57a0`, `63daf0170978` |
| [`telegram_4_fuera_de_alcance_y_start.webp`](docs/evidencias/telegram_4_fuera_de_alcance_y_start.webp) | Corrección por umbral a fuera de alcance (similitud máxima 0,188 < 0,37) y el mensaje de `/start` | `ec7cb817b8b2` |

**Errores del modelo ajustado observados en estas capturas** (las decisiones del agente y los resultados de la herramienta fueron correctos en todos los casos):
- **Contenido (RAG, traza `99e4b3da1a98`):** la fuente correcta (C3, diapositiva 9, similitud 0,676) se recuperó y se citó, pero el modelo la parafraseó mal. Escribió que RBAC evalúa "cómo se pasa de un rol a otro" (la diapositiva dice "Eres 'Cajero', luego pasas"). Presentó "un horario de 8 AM" como contexto anómalo, cuando en la diapositiva es el ejemplo de contexto permitido. Agregó "RBAC es más sencillo", que no está en la fuente, y omitió el riesgo de RBAC ("funciona en cualquier lugar si la clave es robada").
- **Formato (herramienta):** agrega "Fuentes: [1] Calculadora…" o "[1] Cálculo 1 de 2" a las respuestas de herramienta, lo mismo que se vio en la comparación.
- **Redacción (traza `63daf0170978`):** "0,3 % al día" en lugar de la caída diaria en minutos (4,32 min). Las demás cifras (0,5 h/semana, 2,2 h/mes, 26,3 h/año) son correctas.

Un modelo de 1.7B entrenado con 160 ejemplos aprendió el formato, pero no siempre es fiel al contenido del fragmento. Por eso la respuesta siempre lleva la cita, que permite verificarla contra la fuente.

## Decisión incorrecta y su corrección

Observada en la primera prueba en Telegram (modelo base `qwen3:1.7b`). Trazas en `trazas/trazas.jsonl`.

| | Antes (traza `4808110b6dc9`) | Después (traza `aad4405b4a72`) |
|---|---|---|
| Pregunta | "Cuantas horas al año permite un SLA de 99,9% y uno de 99,8?" | La misma |
| Decisión | `tool.downtime_permitido` con **un** argumento: `sla = 99.9` | `tool.downtime_permitido` con **dos** llamadas: `99.9` y `99.8` |
| Resultado de la herramienta | 8,76 h/año | 8,76 h/año y 17,52 h/año |
| Respuesta | Inventó "8,76 horas también" para 99,8 % (lo correcto es 17,52 h) | Ambas cifras correctas |

**Causa:** la regla solo reconocía porcentajes con "%" y la de caída permitida admitía un único SLA. Con "99,9 % y 99,8 %" (los dos con "%") la pregunta ni siquiera llegaba a la herramienta: iba a RAG y el modelo inventó "~8,9 h/año" (traza `29b07cfa1172`).

**Corrección:** decimales sin "%" cuentan como porcentaje si la pregunta ya trae uno explícito, y la caída permitida hace una llamada por SLA. Quedó protegida por el test `test_regresion_dos_sla_uno_sin_signo_de_porcentaje`, escrito primero para reproducir el fallo.

**Segundo caso, en el VPS:**

| | Antes (traza `64e44fb05189`) | Después (traza `8d60428687f0`) |
|---|---|---|
| Pregunta | "Cuantos minutos al mes permite un SLA de 99,2?" | La misma |
| Decisión | `rag`: el número no llevaba "%" y no había otro porcentaje explícito | `tool.downtime_permitido` con `sla = 99.2` |
| Respuesta | El modelo inventó un cálculo y dio "~9,65 h/mes" | 350,4 min/mes (5,84 h), el valor correcto; el modelo base todavía copia el JSON de la herramienta en vez de redactar (problema de formato que debe corregir el fine-tuning) |

**Corrección:** un decimal sin "%" también cuenta como porcentaje si la pregunta habla de SLA o disponibilidad. Test: `test_regresion_sla_sin_signo_de_porcentaje`.

**Tercer caso, en la prueba de despliegue limpio (2026-12-01):** el error no fue de clasificación sino de presentación del modelo ajustado.

| | Antes | Después |
|---|---|---|
| Pregunta | "¿Cuántos minutos al mes permite un SLA de 99,95 %?" | La misma |
| Decisión y herramienta | `tool.downtime_permitido`, `sla = 99.95`; la calculadora devuelve los cuatro periodos (21,9 min/mes, 262,8 min/año…) | Igual |
| Contexto que ve el modelo | Los cuatro periodos, en minutos y horas | Solo el periodo y la unidad pedidos: `"mes": {"minutos": 21.9}` |
| Respuesta | "**262,8 min al mes**" (la cifra anual) | "**21,9 min al mes**" |

**Causa:** con cuatro periodos y dos unidades a la vista, el modelo de 1.7B a veces toma la cifra equivocada. Ya había pasado antes (525,6 min y 2.628 min presentados como mensuales, y 0,73 h/mes presentado como anual).

**Corrección:** en lugar de confiar en que el modelo elija bien, el loop le quita la ambigüedad (`agente/agente.py`, `periodos_pedidos` y `unidades_pedidas`). Si la pregunta nombra un periodo ("al mes", "anual") o una unidad ("minutos", "horas"), el modelo solo ve ese periodo y esa unidad. En un seguimiento ("Y uno de 99,9?") se conservan los de la pregunta anterior. Si la pregunta no nombra periodo, ve mes y año. La traza conserva el resultado completo de la calculadora y registra qué se le mostró al modelo (`periodos_contexto`, `unidades_contexto`). Tests: `test_regresion_el_modelo_solo_ve_el_periodo_pedido` y otros 6.

Verificado con el modelo ajustado: 99,95 % → 21,9 min/mes; 99,5 % → 219 min/mes y su seguimiento 99,9 % → 43,8 min/mes; 99,9 % y 99,8 % → 8,76 h y 17,52 h al año, todos correctos. **Limitación que queda:** cuando la pregunta no nombra periodo ("¿Cuánto downtime permite 99,9 %?"), la cifra anual sale bien, pero la redacción del valor mensual puede ser imprecisa ("0,1 % en un periodo de 730 h").

**Hallazgo relacionado:** "Y uno de 99,7?" después de un cálculo iba a fuera de alcance porque el agente no recordaba el mensaje anterior. Se agregó la memoria mínima descrita en las decisiones de diseño.

## Primera prueba con los modelos base (equipo de desarrollo)

Ollama en Docker con 16 CPU y ~7,6 GB de RAM asignados; cuantización Q4_K_M; mismas 4 preguntas de prueba (no son del conjunto de comparación).

| | qwen3:1.7b | qwen3:4b-instruct |
|---|---|---|
| Velocidad de escritura (decodificación) | 15,9 tokens/s | 7,7 tokens/s |
| Pregunta RAG (primera ejecución, ~1.530 tokens de entrada) | 45 s | 104 s |
| Pregunta de herramienta | 13 s | 31 s |
| Saludo / fuera de alcance | 5–6 s | 6–10 s |
| Cita en el texto ([1]) y "Fuentes" con título y ubicación | ✗ ("Fuentes: [1], [2]" sin título) | ✓ |
| Respeta el formato de herramienta | ✗ (agrega "Fuentes", fórmula en LaTeX) | Parcial (agrega "Fuentes") |

- Después de la primera petición, Ollama reutiliza en caché el prompt de sistema, que es común a todas las peticiones; lo que domina la latencia en CPU es la escritura de la respuesta.
- Los fallos de formato del modelo base son justo lo que mide la comparación y lo que el fine-tuning debe corregir.
- Estas cifras son del equipo de desarrollo. El informe de latencia oficial se hará en el VPS con las diez preguntas de comparación.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests/
```

107 tests: 46 de la calculadora, 25 del clasificador, 18 del loop de decisión, 8 del bot y 10 de la puntuación de la comparación. Los del clasificador usan preguntas propias, distintas de los conjuntos congelados. Los de la calculadora verifican los valores de las diapositivas del curso (tabla de "nueves" y SLA compuesto de C2), las tres preguntas de herramienta del conjunto de comparación, propiedades como "la serie nunca supera al componente más débil" y los casos límite de validación.

## Resultados de recuperación

18 preguntas de `data/eval_questions.json`, k declarado = 4. Una pregunta es acierto si alguno de los k fragmentos recuperados pertenece a su fuente esperada (documento y ubicación). Búsqueda vectorial exacta, resultados idénticos en ejecuciones repetidas.

| Modelo de embeddings | Modo | Recall@1 | **Recall@4** | Recall@8 | RAM del recuperador | Latencia por consulta (mediana) |
|---|---|---|---|---|---|---|
| paraphrase-multilingual-mpnet-base-v2 | vector | 7/18 | **10/18** (56 %) | 13/18 | ~1.380 MB | 20 ms |
| paraphrase-multilingual-mpnet-base-v2 | híbrido | 11/18 | **15/18** (83 %) | 16/18 | ~1.380 MB | 25 ms |
| embeddinggemma-300m | vector | 16/18 | **18/18** (100 %) | 18/18 | ~545 MB | 34 ms |
| embeddinggemma-300m | híbrido | 16/18 | **17/18** (94 %) | 17/18 | ~545 MB | 32 ms |
| (sin embeddings) | BM25 | 12/18 | **16/18** (89 %) | 16/18 | — | — |
| Qwen3-Embedding-0.6B-Q | — | descartado (ver decisiones) | | | ~5 GB al indexar | — |

- Detalle por pregunta: `eval/results/recall_<perfil>_<modo>.md`. Reproducir con `python -m eval.recall_at_k --matriz`.
- RAM y latencia medidas en el equipo de desarrollo con `python -m eval.recursos_recuperacion --perfil <perfil> --modo <modo>`. La RAM es el aumento de memoria del proceso al cargar el recuperador. En el VPS se volverán a medir.
- **Limitación declarada:** la configuración de recuperación se eligió mirando estas mismas 18 preguntas, así que el recall reportado puede ser algo optimista respecto de preguntas nuevas.
