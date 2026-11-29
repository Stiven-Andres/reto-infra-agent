# Agente de IA para Infraestructura de TI — Ruta 1 (fine-tuning)

Agente especializado en Infraestructura de TI con RAG, herramienta de cálculo propia,
lógica de decisión escrita a mano, modelo ajustado con LoRA/QLoRA y canal de Telegram,
desplegado con Docker Compose en un VPS.

> Estado: en construcción (paso 1 — preparación del repositorio).

## Configuración de secretos

1. Copia `.env.example` como `.env`.
2. Llena los valores. El archivo `.env` está excluido del control de versiones.

## Secciones pendientes

- Requisitos y pasos para levantar el proyecto
- Diagrama de arquitectura
- Corpus y fuentes
- Declaración de separación entre datos de entrenamiento y de evaluación
- Función de cada modelo y justificación
- Resultados: recall@k, comparación base vs ajustado, latencia
