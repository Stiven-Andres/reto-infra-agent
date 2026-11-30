# Imagen del agente + bot de Telegram.
# Los datos pesados (índice de Chroma, modelo de embeddings, corpus y trazas) NO van en la
# imagen: se montan como volúmenes desde docker-compose.yml. Así la imagen es liviana y el
# índice se puede reconstruir o copiar sin volver a construirla.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    HF_HUB_DISABLE_SYMLINKS_WARNING=1

WORKDIR /app

# Dependencias primero: esta capa se reutiliza mientras requirements.txt no cambie
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código de la aplicación
COPY agente/ agente/
COPY bot/ bot/
COPY herramientas/ herramientas/
COPY ingesta/ ingesta/
COPY rag/ rag/
COPY scripts/ scripts/
COPY corpus/manifest.json corpus/sources.md corpus/

# Usuario sin privilegios
RUN useradd --create-home --uid 1000 agente && chown -R agente /app
USER agente

CMD ["python", "-m", "bot.telegram_bot"]
