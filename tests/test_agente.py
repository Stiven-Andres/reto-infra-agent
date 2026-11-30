"""Tests del loop de decisión con un recuperador falso (no carga modelos)."""

import json
from dataclasses import dataclass

from agente.agente import Agente, generador_plantilla
from ingesta.config import UMBRAL_RELEVANCIA


@dataclass
class FragmentoFalso:
    texto: str
    metadatos: dict
    similitud: float


class RecuperadorFalso:
    def __init__(self, similitud: float):
        self.similitud = similitud
        self.llamadas = 0

    def recuperar(self, pregunta, k=4):
        self.llamadas += 1
        return [FragmentoFalso("CAP: consistencia, disponibilidad y tolerancia a particiones.",
                               {"doc_id": "C6", "titulo": "Infografías CAP", "ubicacion": "infografía 2/3"},
                               self.similitud)]


def agente(similitud=0.8, tmp_path=None):
    rec = RecuperadorFalso(similitud)
    archivo = (tmp_path / "trazas.jsonl") if tmp_path else None
    return Agente(rec, generador_plantilla, archivo), rec


def test_tool_no_consulta_el_corpus():
    a, rec = agente()
    r = a.responder("¿Cuántos minutos al mes permite un SLA de 99,9 %?")
    assert r.traza["tipo_final"] == "tool"
    assert r.traza["herramienta"]["resultado"]["downtime_permitido"]["mes"]["minutos"] == 43.8
    assert rec.llamadas == 0


def test_rag_incluye_la_cita_en_el_contexto():
    a, rec = agente(similitud=0.8)
    r = a.responder("¿Qué es el teorema CAP?")
    assert r.traza["tipo_final"] == "rag" and rec.llamadas == 1
    assert "Fuente: Infografías CAP, infografía 2/3" in r.texto


def test_fuera_de_alcance_por_baja_similitud():
    a, _ = agente(similitud=UMBRAL_RELEVANCIA - 0.01)
    r = a.responder("¿Qué película me recomiendas?")
    assert r.traza["clasificacion"]["tipo"] == "rag"
    assert r.traza["tipo_final"] == "fuera_de_alcance"
    assert "correccion" in r.traza
    assert "Fuente:" not in r.texto


def test_direct_no_usa_corpus_ni_herramienta():
    a, rec = agente()
    r = a.responder("Hola")
    assert r.traza["tipo_final"] == "direct" and rec.llamadas == 0 and "herramienta" not in r.traza


def test_error_de_herramienta_llega_al_generador():
    a, _ = agente()
    r = a.responder("¿Cuánta caída permite un SLA de 120 %?")
    assert "error" in r.traza["herramienta"]["resultado"]


def test_traza_se_guarda_en_jsonl(tmp_path):
    a, _ = agente(tmp_path=tmp_path)
    a.responder("Hola")
    a.responder("¿Qué es el teorema CAP?")
    lineas = (tmp_path / "trazas.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 2
    traza = json.loads(lineas[1])
    for clave in ("id", "fecha_utc", "pregunta", "clasificacion", "tipo_final", "recuperacion", "latencia_ms", "respuesta"):
        assert clave in traza
