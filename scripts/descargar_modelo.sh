#!/usr/bin/env sh
# Descarga el GGUF del modelo ajustado desde el repositorio PRIVADO de Hugging Face.
# Lee HF_TOKEN (token de solo lectura) del archivo .env, sin mostrarlo.
#
# Uso (en la carpeta del proyecto):
#   sh scripts/descargar_modelo.sh
set -eu

REPO="StivenPaloma/qwen3-1.7b-reto-infra-gguf"
ARCHIVO="qwen3-1.7b-reto-infra.Q4_K_M.gguf"
DESTINO="models/gguf/$ARCHIVO"

TOKEN=$(grep -E '^HF_TOKEN=' .env | head -1 | cut -d= -f2- | tr -d '\r')
[ -n "$TOKEN" ] || { echo "Falta HF_TOKEN en .env"; exit 1; }

mkdir -p models/gguf
echo "Descargando $ARCHIVO de $REPO ..."
curl -fL --progress-bar -H "Authorization: Bearer $TOKEN" \
  "https://huggingface.co/$REPO/resolve/main/$ARCHIVO" -o "$DESTINO.part"
mv "$DESTINO.part" "$DESTINO"
ls -l "$DESTINO"
sha256sum "$DESTINO"
