"""Descarga las fuentes públicas del corpus listadas en corpus/manifest.json.

Los archivos se guardan en corpus/publico/ (excluido de Git) y se registra
fecha, tamaño y SHA-256 de cada uno en corpus/publico/_registro.json, para
poder demostrar qué versión exacta se indexó.

Uso:
    python scripts/download_corpus.py          # descarga solo lo que falta
    python scripts/download_corpus.py --force  # vuelve a descargar todo
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MANIFIESTO = RAIZ / "corpus" / "manifest.json"
DESTINO = RAIZ / "corpus" / "publico"
REGISTRO = DESTINO / "_registro.json"
USER_AGENT = "Mozilla/5.0 (compatible; corpus-downloader/1.0)"
TIMEOUT_S = 60


def descargar(url: str) -> bytes:
    peticion = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(peticion, timeout=TIMEOUT_S) as respuesta:
        return respuesta.read()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="volver a descargar aunque el archivo exista")
    args = parser.parse_args()

    fuentes = json.loads(MANIFIESTO.read_text(encoding="utf-8"))["fuentes"]
    DESTINO.mkdir(parents=True, exist_ok=True)
    registro = json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else {}

    fallos = []
    for fuente in fuentes:
        ruta = DESTINO / fuente["archivo"]
        if ruta.exists() and not args.force:
            if fuente["id"] not in registro:
                # Archivo puesto a mano (p. ej. un sitio que rechaza descargas automáticas)
                contenido = ruta.read_bytes()
                registro[fuente["id"]] = {
                    "url": fuente["url"],
                    "archivo": fuente["archivo"],
                    "bytes": len(contenido),
                    "sha256": hashlib.sha256(contenido).hexdigest(),
                    "descargado_utc": None,
                    "origen": "manual",
                }
                print(f"[manual]   {fuente['id']:6} registrado (descargado a mano)")
            else:
                print(f"[omitido]  {fuente['id']:6} ya existe")
            continue
        try:
            contenido = descargar(fuente["url"])
        except Exception as error:  # se reporta y se sigue con las demás
            print(f"[ERROR]    {fuente['id']:6} {fuente['url']} -> {error}")
            fallos.append(fuente["id"])
            continue
        ruta.write_bytes(contenido)
        registro[fuente["id"]] = {
            "url": fuente["url"],
            "archivo": fuente["archivo"],
            "bytes": len(contenido),
            "sha256": hashlib.sha256(contenido).hexdigest(),
            "descargado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        print(f"[ok]       {fuente['id']:6} {len(contenido):>9,} B  {fuente['archivo']}")

    REGISTRO.write_text(json.dumps(registro, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(fuentes) - len(fallos)}/{len(fuentes)} fuentes disponibles en {DESTINO}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
