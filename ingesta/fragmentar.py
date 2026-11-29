"""Fragmentación de secciones en trozos de ~800 caracteres con ~150 de solapamiento.

Reglas:
- Un fragmento nunca cruza secciones (diapositiva, página, sección de RFC/web),
  así cada fragmento conserva una única cita exacta.
- Se corta preferentemente en saltos de párrafo y, si un párrafo es demasiado
  largo, en finales de oración.
- El solapamiento repite el final del fragmento anterior para no partir una idea.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ingesta.extraer import Seccion

TAMANO = 800
SOLAPAMIENTO = 150


@dataclass
class Fragmento:
    id: str
    texto: str            # lo que verá el modelo generador
    texto_embedding: str  # texto + contexto de documento y ubicación, para mejorar la búsqueda
    metadatos: dict


def _unidades(texto: str) -> list[str]:
    """Párrafos; los que superan TAMANO se dividen en oraciones."""
    unidades = []
    for parrafo in texto.split("\n"):
        parrafo = parrafo.strip()
        if not parrafo:
            continue
        if len(parrafo) <= TAMANO:
            unidades.append(parrafo)
        else:
            unidades += [o for o in re.split(r"(?<=[.!?;:])\s+", parrafo) if o]
    return unidades


def _cola(texto: str) -> str:
    """Últimos ~SOLAPAMIENTO caracteres, empezando en un límite de palabra."""
    if len(texto) <= SOLAPAMIENTO:
        return texto
    corte = texto.find(" ", len(texto) - SOLAPAMIENTO)
    return texto[corte + 1:] if corte != -1 else texto[-SOLAPAMIENTO:]


def fragmentar_seccion(seccion: Seccion, indice: int) -> list[Fragmento]:
    trozos, actual = [], ""
    for unidad in _unidades(seccion.texto):
        while len(unidad) > TAMANO:  # oración gigante (p. ej. tablas aplanadas): corte duro
            unidad_corta, unidad = unidad[:TAMANO], unidad[TAMANO - SOLAPAMIENTO:]
            if actual:
                trozos.append(actual)
                actual = ""
            trozos.append(unidad_corta)
        if actual and len(actual) + 1 + len(unidad) > TAMANO:
            trozos.append(actual)
            actual = _cola(actual) + "\n" + unidad
        else:
            actual = f"{actual}\n{unidad}" if actual else unidad
    if actual:
        trozos.append(actual)

    fragmentos = []
    for n, trozo in enumerate(trozos):
        metadatos = {
            "doc_id": seccion.doc_id,
            "titulo": seccion.titulo,
            "ubicacion": seccion.ubicacion,
            "origen": seccion.origen,
            "url": seccion.url,
            "fragmento": n,
        }
        fragmentos.append(Fragmento(
            id=f"{seccion.doc_id}::{indice:04d}::{n:02d}",
            texto=trozo,
            texto_embedding=f"{seccion.titulo} — {seccion.ubicacion}\n{trozo}",
            metadatos=metadatos,
        ))
    return fragmentos


def fragmentar(secciones: list[Seccion]) -> list[Fragmento]:
    fragmentos = []
    for indice, seccion in enumerate(secciones):
        fragmentos += fragmentar_seccion(seccion, indice)
    return fragmentos
