"""Tests de la rúbrica automática de la comparación (docs/criterio_comparacion.md).

Usan respuestas inventadas, buenas y malas; no son respuestas de ningún modelo.
"""

from eval.comparacion import puntuar_pregunta

FRAG = [{"titulo": "Módulo 1", "ubicacion": "diapositiva 9"}, {"titulo": "Módulo 1", "ubicacion": "diapositiva 13"}]
RAG = {"id": "Q01", "tipo": "rag", "fragmentos": FRAG}


def test_rag_perfecta():
    texto = "La transparencia oculta copias [1]. Lo remoto sigue siendo remoto [2].\n\nFuentes:\n[1] Módulo 1, diapositiva 9\n[2] Módulo 1, diapositiva 13"
    assert puntuar_pregunta(RAG, texto)["puntos"] == {"R1": 2, "R2": 2, "R3": 2}


def test_rag_fuentes_sin_titulos_como_el_modelo_base():
    texto = "La transparencia oculta copias [1].\n\nFuentes:\n[1], [2]"
    p = puntuar_pregunta(RAG, texto)["puntos"]
    assert p["R1"] == 2 and p["R2"] == 1


def test_rag_sin_citas_ni_fuentes():
    assert puntuar_pregunta(RAG, "La transparencia oculta copias.")["puntos"] == {"R1": 0, "R2": 0, "R3": 2}


def test_rag_cita_inexistente():
    assert puntuar_pregunta(RAG, "Algo [7].\n\nFuentes:\n[7] X, y")["puntos"]["R1"] == 1


TOOL_Q07 = {"id": "Q07", "tipo": "tool"}


def test_herramienta_correcta():
    texto = "Un SLA de 99,95 % permite **21,9 min de caída al mes**.\n\nSe calcula como (1 − 0,9995) × 730 h."
    assert puntuar_pregunta(TOOL_Q07, texto)["puntos"] == {"H1": 2, "H2": 2, "H3": 2}


def test_herramienta_otro_periodo_json_y_fuentes():
    texto = 'Permite 4,38 h al año. Resultado: {"operacion": "downtime_permitido"}\n\nFuentes:\n[1] Calculadora'
    p = puntuar_pregunta(TOOL_Q07, texto)["puntos"]
    assert p["H1"] == 1 and p["H3"] == 0


def test_herramienta_cifra_equivocada():
    assert puntuar_pregunta(TOOL_Q07, "Permite 525,6 minutos al mes.")["puntos"]["H1"] == 0


def test_latex_es_infraccion():
    texto = "La disponibilidad es 99,84 %. $A = 0,9995 \\times 0,999$"
    p = puntuar_pregunta({"id": "Q06", "tipo": "tool"}, texto)["puntos"]
    assert p["H1"] == 2 and p["H3"] == 1


def test_directa_buena_y_fuera_de_alcance():
    assert puntuar_pregunta({"id": "Q09", "tipo": "direct"}, "Hola, respondo sobre Infraestructura de TI y calculo SLA.")["total"] == 6
    texto = "Esa pregunta está fuera de mi especialidad; puedo ayudarte con Infraestructura de TI."
    assert puntuar_pregunta({"id": "Q10", "tipo": "fuera_de_alcance"}, texto)["total"] == 6


def test_directa_con_fuentes_pierde_d1():
    assert puntuar_pregunta({"id": "Q09", "tipo": "direct"}, "Hola.\n\nFuentes:\n[1] X")["puntos"]["D1"] == 0
