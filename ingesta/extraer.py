"""Extracción de texto del corpus en secciones citables.

Cada fuente se convierte en una lista de Seccion. Una sección es la unidad
mínima de cita: una diapositiva, una página de PDF, una sección de RFC o una
sección (h2/h3) de una página web. Los fragmentos nunca cruzan secciones, así
cada fragmento tiene una sola cita exacta.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup

RAIZ = Path(__file__).resolve().parent.parent
CURSO = RAIZ / "corpus" / "curso"
PUBLICO = RAIZ / "corpus" / "publico"
MANIFIESTO = RAIZ / "corpus" / "manifest.json"


@dataclass
class Seccion:
    doc_id: str      # p. ej. "C2", "P10", "P11-2"
    titulo: str      # título del documento
    ubicacion: str   # p. ej. "diapositiva 7", "página 12", "§4.1 Handshake Protocol"
    texto: str
    origen: str      # "curso" o "publico"
    url: str = ""


# ---------------------------------------------------------------- utilidades

def _limpiar(texto: str) -> str:
    texto = texto.replace("­", "")              # guiones suaves
    texto = re.sub(r"[ \t ]+", " ", texto)
    texto = re.sub(r" *\n *", "\n", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


# Secciones sin contenido técnico útil para responder (bibliografía, agradecimientos, avisos del sitio)
_SECCIONES_DESCARTADAS = re.compile(
    r"references|acknowledg|contributors|authors?'? address|about the author|newsletter|"
    r"^community$|^feedback$|on this page",
    re.I,
)


def _descartar(nombre_seccion: str) -> bool:
    return bool(_SECCIONES_DESCARTADAS.search(nombre_seccion))


def _lineas_repetidas(paginas: list[str], umbral: float = 0.5) -> set[str]:
    """Líneas que aparecen en más del `umbral` de las páginas (pies, encabezados)."""
    conteo = Counter()
    for pagina in paginas:
        conteo.update({linea.strip() for linea in pagina.splitlines() if linea.strip()})
    minimo = max(2, int(len(paginas) * umbral))
    return {linea for linea, n in conteo.items() if n >= minimo}


# ---------------------------------------------------------------- PDF

def extraer_pdf(ruta: Path, doc_id: str, titulo: str, origen: str, unidad: str, url: str = "") -> list[Seccion]:
    """Una sección por página. `unidad` es "diapositiva" o "página"."""
    with pymupdf.open(ruta) as doc:
        paginas = [pagina.get_text("text") for pagina in doc]
    repetidas = _lineas_repetidas(paginas)
    secciones = []
    for numero, texto in enumerate(paginas, start=1):
        lineas = [l for l in texto.splitlines() if l.strip() not in repetidas]
        lineas = [l for l in lineas if not re.fullmatch(r"\s*\d{1,3}(\s*/\s*\d{1,3})?\s*", l)]  # números de página
        # Nota: los títulos con letras espaciadas ("B A L A N C E O D E C A R G A") se dejan
        # tal cual: el PDF no conserva los espacios entre palabras y unirlos produce basura.
        limpio = _limpiar("\n".join(lineas))
        if len(limpio.split()) >= 5:  # páginas solo-imagen o vacías no aportan texto
            secciones.append(Seccion(doc_id, titulo, f"{unidad} {numero}", limpio, origen, url))
    return secciones


# ---------------------------------------------------------------- transcripciones Markdown

def extraer_transcripcion(ruta: Path) -> list[Seccion]:
    """Divide por encabezados '## ' y descarta el front matter y los comentarios HTML."""
    texto = ruta.read_text(encoding="utf-8")
    meta = {}
    if texto.startswith("---"):
        _, cabecera, texto = texto.split("---", 2)
        for linea in cabecera.strip().splitlines():
            clave, _, valor = linea.partition(":")
            meta[clave.strip()] = valor.strip()
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    secciones = []
    for bloque in re.split(r"^## ", texto, flags=re.M)[1:]:
        encabezado, _, cuerpo = bloque.partition("\n")
        # "Diapositiva 5 — Título" -> ubicación "diapositiva 5"; el título se conserva en el texto
        ubicacion = encabezado.split("—")[0].strip().lower()
        cuerpo = _limpiar(f"{encabezado.split('—', 1)[-1].strip()}\n{cuerpo}")
        secciones.append(Seccion(meta["id"], meta["titulo"], ubicacion, cuerpo, "curso"))
    return secciones


# ---------------------------------------------------------------- RFC (texto plano)

_RFC_RUIDO = re.compile(r"^(RFC \d+ .+ \w+ \d{4}|.+\[Page \d+\])$")
_RFC_SECCION = re.compile(r"^(\d+(?:\.\d+)*)\.?\s{1,3}(\S.*)$|^(Appendix [A-Z](?:\.\d+)*)\.?\s+(\S.*)$")


def extraer_rfc(ruta: Path, doc_id: str, titulo: str, url: str) -> list[Seccion]:
    """Una sección por encabezado numerado de columna 0 (el índice está indentado y no coincide)."""
    numero_rfc = re.search(r"rfc(\d+)", ruta.name).group(1)
    lineas = [l for l in ruta.read_text(encoding="utf-8").replace("\f", "\n").splitlines()
              if not _RFC_RUIDO.match(l.strip())]
    secciones, actual, cuerpo = [], None, []

    def cerrar():
        if actual and not _descartar(actual) and len(" ".join(cuerpo).split()) >= 5:
            secciones.append(Seccion(doc_id, titulo, f"RFC {numero_rfc} §{actual}", _limpiar("\n".join(cuerpo)), "publico", url))

    for linea in lineas:
        m = _RFC_SECCION.match(linea) if linea and not linea[0].isspace() else None
        if m:
            cerrar()
            num, nombre = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            actual, cuerpo = f"{num} {nombre.strip()}", []
        elif actual:
            cuerpo.append(linea)
    cerrar()
    return secciones


# ---------------------------------------------------------------- HTML

# Contenedor del contenido principal de cada sitio (verificado a mano por sitio)
_SELECTORES = {"P3": "body", "P4": "body", "P6": "#post-content"}
_RUIDO_HTML = "script, style, noscript, nav, header, footer, aside, form, button, svg"
# Menús y barras laterales que algunos sitios no marcan con <nav> o <aside>
_RUIDO_POR_SITIO = {"P3": ".dropdown, .sub-menu, li.menu-item, .page-sidebar, .table-of-contents"}


def extraer_html(ruta: Path, doc_id: str, titulo: str, url: str) -> list[Seccion]:
    """Una sección por encabezado h2/h3 dentro del contenido principal."""
    sopa = BeautifulSoup(ruta.read_bytes(), "html.parser")
    sitio = doc_id.split("-")[0]
    if sitio in _RUIDO_POR_SITIO:
        for nodo in sopa.select(_RUIDO_POR_SITIO[sitio]):
            nodo.decompose()
    contenedor = sopa.select_one(_SELECTORES.get(doc_id.split("-")[0], "main")) or sopa.body
    for nodo in contenedor.select(_RUIDO_HTML):
        nodo.decompose()

    secciones, encabezado, partes = [], "introducción", []

    def cerrar():
        texto = _limpiar("\n".join(partes))
        if not _descartar(encabezado) and len(texto.split()) >= 8:
            secciones.append(Seccion(doc_id, titulo, f"sección «{encabezado}»", texto, "publico", url))

    for nodo in contenedor.find_all(["h1", "h2", "h3", "p", "li", "td", "pre", "blockquote", "dd", "dt"]):
        if nodo.find_parent(["li", "td", "blockquote", "dd"]) and nodo.name in ("p", "li"):
            continue  # evita duplicar texto anidado
        texto = nodo.get_text(" ", strip=True)
        if not texto:
            continue
        if nodo.name in ("h2", "h3"):
            cerrar()
            encabezado, partes = texto, []
        elif nodo.name != "h1":
            partes.append(("- " if nodo.name == "li" else "") + texto)
    cerrar()
    return secciones


# ---------------------------------------------------------------- corpus completo

CURSO_PDF = [  # (id, título, archivo); C3 y C6 son imagen y se leen de sus transcripciones
    ("C1", "Módulo 1 — Fundamentos de los sistemas distribuidos", "C1_fundamentos_sistemas_distribuidos.pdf"),
    ("C2", "Disponibilidad, balanceo de carga, observabilidad, FinOps", "C2_disponibilidad_balanceo_observabilidad_finops.pdf"),
    ("C4", "Unidad 04 — Documentación de arquitectura de infraestructura", "C4_documentacion_arquitectura.pdf"),
]


def extraer_corpus() -> list[Seccion]:
    secciones: list[Seccion] = []
    for doc_id, titulo, archivo in CURSO_PDF:
        secciones += extraer_pdf(CURSO / archivo, doc_id, titulo, "curso", "diapositiva")
    for ruta in sorted((CURSO / "transcripciones").glob("*.md")):
        secciones += extraer_transcripcion(ruta)

    for fuente in json.loads(MANIFIESTO.read_text(encoding="utf-8"))["fuentes"]:
        ruta = PUBLICO / fuente["archivo"]
        if not ruta.exists():
            print(f"[aviso] falta {ruta.name}; ejecute scripts/download_corpus.py")
            continue
        args = (ruta, fuente["id"], fuente["titulo"])
        if ruta.suffix == ".pdf":
            secciones += extraer_pdf(*args, "publico", "página", fuente["url"])
        elif ruta.suffix == ".txt":
            secciones += extraer_rfc(*args, fuente["url"])
        else:
            secciones += extraer_html(*args, fuente["url"])
    return secciones
