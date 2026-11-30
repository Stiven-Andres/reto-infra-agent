"""Servicio de un solo uso de Docker Compose (`preparar`): deja listo el host antes de levantar el agente.

1. Descarga el GGUF del modelo ajustado desde Hugging Face si aún no está en models/gguf/,
   y verifica tamaño y SHA-256 (los mismos de Colab, Hugging Face y el VPS).
2. Da las carpetas montadas al usuario sin privilegios del contenedor del bot (uid 1000), para
   que pueda escribir trazas y la caché del modelo de embeddings. En Docker Desktop (Windows/Mac)
   el cambio de dueño no aplica y se ignora.

Solo usa la biblioteca estándar: corre en la imagen python:3.13-slim, como root.
Si el repositorio de Hugging Face fuera privado, se puede pasar HF_TOKEN (solo lectura) en el .env.
"""

from __future__ import annotations

import hashlib
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = "StivenPaloma/qwen3-1.7b-reto-infra-gguf"
ARCHIVO = "qwen3-1.7b-reto-infra.Q4_K_M.gguf"
TAMANO = 1_107_409_312
SHA256 = "64781ad0d691058030531217ca2b97c9859de7ca27a18dd5c9686600407138d3"
MAX_INTENTOS = 10

RAIZ = Path(os.getenv("RAIZ_APP", "/app"))
DESTINO = RAIZ / "models" / "gguf" / ARCHIVO
CARPETAS_BOT = ["models", "trazas", "chroma_data"]
UID = 1000


def _sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def descargar_gguf() -> None:
    if DESTINO.exists() and DESTINO.stat().st_size == TAMANO:
        print(f"GGUF ya presente: {DESTINO}")
        return
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{REPO}/resolve/main/{ARCHIVO}"
    token = os.getenv("HF_TOKEN", "").strip()
    parcial = DESTINO.with_suffix(".part")
    print(f"Descargando {ARCHIVO} (~1,1 GB) de {REPO} ...", flush=True)
    # La conexión con la CDN se puede cortar a mitad de la descarga (observado en una prueba):
    # se reanuda desde el último byte recibido (HTTP Range) hasta MAX_INTENTOS veces.
    siguiente = 0
    for intento in range(1, MAX_INTENTOS + 1):
        leidos = parcial.stat().st_size if parcial.exists() else 0
        if leidos >= TAMANO:
            break
        peticion = urllib.request.Request(url, headers={"User-Agent": "reto-infra-agent",
                                                        "Range": f"bytes={leidos}-"})
        if token:
            peticion.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(peticion, timeout=60) as r, parcial.open("ab") as f:
                if leidos and r.status != 206:  # el servidor ignoró el Range: empezar de cero
                    f.truncate(0)
                    leidos = 0
                while bloque := r.read(1 << 20):
                    f.write(bloque)
                    leidos += len(bloque)
                    if leidos >= siguiente:
                        print(f"  {leidos / TAMANO:.0%}", flush=True)
                        siguiente = (leidos // (TAMANO // 10) + 1) * (TAMANO // 10)
        except urllib.error.HTTPError as e:
            sys.exit(f"Hugging Face respondió {e.code} al descargar el GGUF"
                     + (" (¿repositorio privado? definir HF_TOKEN en .env)" if e.code in (401, 403) else ""))
        except (urllib.error.URLError, OSError) as e:
            print(f"  conexión interrumpida ({e}); reintento {intento}/{MAX_INTENTOS}", flush=True)
            continue
        if leidos < TAMANO:
            print(f"  descarga cortada en {leidos:,} de {TAMANO:,} bytes; reanudando ({intento}/{MAX_INTENTOS})", flush=True)
    if parcial.stat().st_size != TAMANO or _sha256(parcial) != SHA256:
        parcial.unlink()
        sys.exit("El GGUF descargado no coincide con el tamaño o el SHA-256 esperados; volver a ejecutar")
    parcial.replace(DESTINO)
    print("GGUF descargado y verificado (SHA-256 correcto)")


def dar_permisos() -> None:
    for nombre in CARPETAS_BOT:
        carpeta = RAIZ / nombre
        carpeta.mkdir(parents=True, exist_ok=True)
        try:
            for ruta in [carpeta, *carpeta.rglob("*")]:
                os.chown(ruta, UID, UID)
        except (PermissionError, OSError) as e:
            print(f"Aviso: no se pudo cambiar el dueño de {carpeta} ({e}); en Docker Desktop no hace falta")
            continue
    print(f"Carpetas {', '.join(CARPETAS_BOT)} asignadas al uid {UID}")


if __name__ == "__main__":
    descargar_gguf()
    dar_permisos()
