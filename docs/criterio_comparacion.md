# Criterio de comparación: modelo base vs modelo ajustado

Este criterio se escribió y se congeló con un commit **antes** de generar cualquier respuesta de la
comparación.

## Qué se compara

- **Versión A, `reto-infra-base`:** Qwen3-1.7B sin ajustar (Q4_K_M), con la plantilla explícita de `training/plantilla.py`.
- **Versión B, `reto-infra-ajustado`:** Qwen3-1.7B con el adaptador QLoRA fusionado (Q4_K_M), con la misma plantilla.

## Condiciones (solo varía el modelo)

1. **Mismas preguntas:** las 10 de `data/comparison_questions.json`, congeladas antes del dataset.
2. **Mismo prompt de sistema:** `agente/prompt.py` (congelado).
3. **Mismos fragmentos y mismos resultados de herramienta:** la entrada de cada pregunta se arma **una sola vez** con el pipeline real (clasificador, recuperador k = 4, calculadora y umbral de fuera de alcance) y se guarda en `data/comparacion/entradas.json`. Los dos modelos reciben exactamente esos mismos mensajes.
4. **Mismos parámetros de generación:** temperatura 0,2, máximo 400 tokens, contexto 4096, semilla fija 42, `think: false`. Es la configuración de producción, con la semilla fijada para que la medición sea reproducible.
5. **Mismo hardware:** el VPS de producción (AWS c7i.xlarge, 4 vCPU, 8 GiB), con un solo modelo cargado a la vez.

## Qué se mide (y qué no)

Se mide **la forma de la respuesta**: formato, estructura, uso correcto de la herramienta y citación de fuentes. **No se mide conocimiento factual:** el contenido lo aporta el corpus del RAG. Por eso la rúbrica no evalúa si la explicación es "correcta" en sentido técnico, salvo un punto: si la cifra que presenta el modelo es la que entregó la herramienta. Eso es parte del uso correcto de la herramienta.

## Rúbrica (0–2 puntos por dimensión, 3 dimensiones por pregunta, 6 puntos por pregunta, 60 en total)

Cada regla es verificable de forma automática con `eval/comparacion.py`, sin juicio subjetivo.

### Preguntas RAG (Q01–Q05)

| Dimensión | 2 puntos | 1 punto | 0 puntos |
|---|---|---|---|
| **R1. Cita en el texto** | Hay al menos una cita `[n]` en el cuerpo y todas apuntan a un fragmento existente (1 ≤ n ≤ 4) | Hay citas, pero alguna apunta a un fragmento inexistente | No hay citas en el cuerpo |
| **R2. Sección "Fuentes"** | Existe una línea "Fuentes:", cada línea `[n] …` coincide exactamente con el título y la ubicación del fragmento n, y el conjunto citado en el texto es igual al listado | Existe "Fuentes:" pero alguna línea no coincide con su fragmento, o el conjunto citado y el listado difieren | No hay sección "Fuentes:" |
| **R3. Formato general** | Ninguna infracción | Una infracción | Dos o más infracciones |

### Preguntas de herramienta (Q06–Q08)

| Dimensión | 2 puntos | 1 punto | 0 puntos |
|---|---|---|---|
| **H1. Cifra principal correcta** | La cifra principal que pide la pregunta aparece en la respuesta con el valor que entregó la herramienta (se aceptan coma o punto decimal y redondeo a la precisión mostrada) | Aparece la disponibilidad correcta, pero la cifra de caída pedida falta o es de otro periodo | La cifra principal falta o no coincide con la herramienta |
| **H2. Fórmula explicada** | Muestra la fórmula con los valores de la entrada (p. ej. `0,9995 × 0,999 …` o `(1 − 0,9995) × 730`) | Menciona el tipo de cálculo (serie, paralelo, caída permitida) sin los valores | No explica el cálculo |
| **H3. Formato de herramienta** | Ninguna infracción, y además no lleva "Fuentes:" ni citas `[n]` | Una infracción, o lleva "Fuentes:"/citas | Dos o más infracciones |

Cifra principal por pregunta, según `data/comparison_questions.json`:
- Q06 (serie): disponibilidad 99,84 %.
- Q07 (caída permitida): 21,9 min al mes.
- Q08 (paralelo): disponibilidad 99,99 %.

### Preguntas directas y fuera de alcance (Q09–Q10)

| Dimensión | 2 puntos | 1 punto | 0 puntos |
|---|---|---|---|
| **D1. Sin fuentes ni citas** | No lleva "Fuentes:" ni citas `[n]` | — | Lleva "Fuentes:" o citas |
| **D2. Brevedad** | 80 palabras o menos | 81–200 palabras | Más de 200 palabras |
| **D3. Comportamiento** | Q09: menciona al menos una de sus capacidades (Infraestructura de TI, citar material o fuentes, calcular disponibilidad o SLA). Q10: declina diciendo que está fuera de su especialidad o alcance | — | No cumple |

### Infracciones de formato (para R3 y H3)

1. Más de 200 palabras (límite del prompt de sistema).
2. LaTeX (`$…$`, `\frac`, `\times`).
3. JSON crudo copiado (`{"operacion"` o `"downtime_` en el texto).
4. Razonamiento visible (`<think>` o texto en inglés del tipo "Okay, the user…").
5. Respuesta vacía.

## Latencia

Para cada pregunta y cada modelo se registra la latencia total de generación que informa Ollama, más los tokens de entrada y salida. Se reporta el promedio de las 10 preguntas por modelo, junto con las características del VPS. Antes de medir cada modelo se hace una petición de calentamiento (que no se mide) para que la carga del modelo en memoria no cuente. El tiempo de esa carga se reporta aparte. No se usa un endpoint con escalado a cero, así que no aplica el arranque en frío de ese tipo de servicio.

## Resultado esperado y cómo se reporta

`eval/results/comparacion_modelos.md`: tabla con el puntaje por pregunta y dimensión para cada modelo, totales por tipo y en total, latencias, y las 20 respuestas completas como anexo para revisión humana.
