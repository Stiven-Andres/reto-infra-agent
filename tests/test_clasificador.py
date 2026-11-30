"""Tests del clasificador por reglas.

Usan preguntas propias, distintas de los conjuntos congelados de evaluación y comparación.
"""

import pytest

from agente.clasificador import clasificar


@pytest.mark.parametrize("pregunta, operacion, argumentos", [
    ("Si mi web depende de un servidor con 99,5 % y una base de datos con 99,9 %, ¿qué disponibilidad tiene en serie?",
     "serie", {"componentes": [99.5, 99.9]}),
    ("Calcula el SLA compuesto de 99.99%, 99.95% y 99.9%",
     "serie", {"componentes": [99.99, 99.95, 99.9]}),
    ("Tengo tres réplicas con 98 % cada una, ¿qué disponibilidad logro?",
     "paralelo", {"componentes": [98.0, 98.0, 98.0]}),
    ("Disponibilidad con redundancia de dos nodos de 95% y 97%",
     "paralelo", {"componentes": [95.0, 97.0]}),
    ("¿Cuánto tiempo de caída al año permite un SLA de 99,99 %?",
     "downtime_permitido", {"sla": 99.99}),
    ("Hola, ¿cuántos minutos de downtime permite 99.5 por ciento?",
     "downtime_permitido", {"sla": 99.5}),
    ("Un equipo tiene un MTTF de 1200 horas y un MTTR de 3 horas, ¿cuál es su disponibilidad?",
     "desde_mttf_mttr", {"mttf_horas": 1200.0, "mttr_horas": 3.0}),
    ("Este mes tuvimos 25 minutos de caída, ¿cumplimos el SLA de 99,95 %?",
     "cumplimiento", {"sla": 99.95, "caida_minutos": 25.0, "periodo": "mes"}),
    ("En el año hubo 2 horas fuera de servicio, ¿se cumplió el 99.9%?",
     "cumplimiento", {"sla": 99.9, "caida_minutos": 120.0, "periodo": "anio"}),
])
def test_tool(pregunta, operacion, argumentos):
    d = clasificar(pregunta)
    assert d.tipo == "tool" and d.operacion == operacion and d.argumentos == argumentos


@pytest.mark.parametrize("pregunta", [
    "Hola",
    "Buenos días!",
    "gracias",
    "¿Quién eres?",
    "¿Qué temas manejas?",
])
def test_direct(pregunta):
    assert clasificar(pregunta).tipo == "direct"


@pytest.mark.parametrize("pregunta", [
    "¿Qué es el teorema CAP?",
    "Hola, ¿qué es un ADR?",                       # saludo + pregunta de contenido -> rag
    "¿Qué es el SLA compuesto?",                   # palabra clave de serie pero sin números -> rag
    "¿Por qué agregar servicios en serie reduce la disponibilidad?",
    "¿Qué significa un 99,9 % de disponibilidad en la práctica?",  # un % sin pedir caída permitida
    "Explica el modelo de responsabilidad compartida",
])
def test_rag(pregunta):
    assert clasificar(pregunta).tipo == "rag"


def test_regresion_dos_sla_uno_sin_signo_de_porcentaje():
    """Decisión incorrecta observada en Telegram (2026-11-30): solo se extraía 99,9 y el
    modelo inventó el resultado de 99,8. Ahora se extraen ambos y se hace una llamada por SLA."""
    d = clasificar("Cuantas horas al año permite un SLA de 99,9% y uno de 99,8?")
    assert d.tipo == "tool" and d.regla == "tool.downtime_permitido"
    assert d.llamadas == [("downtime_permitido", {"sla": 99.9}), ("downtime_permitido", {"sla": 99.8})]


def test_regresion_sla_sin_signo_de_porcentaje():
    """Decisión incorrecta observada en el VPS (2026-11-30): "SLA de 99,2" sin "%" iba a RAG
    y el modelo inventó el cálculo. Si la pregunta habla de SLA o disponibilidad, el decimal es un porcentaje."""
    d = clasificar("Cuantos minutos al mes permite un SLA de 99,2?")
    assert d.tipo == "tool" and d.llamadas == [("downtime_permitido", {"sla": 99.2})]


def test_numero_sin_porcentaje_no_se_toma_si_no_hay_ninguno_con_signo():
    # "99,8" se reconoce como porcentaje (habla de disponibilidad), pero no se pide la caída permitida -> rag
    assert clasificar("¿Qué significa tener 99,8 de disponibilidad?").tipo == "rag"
    # sin "%" y sin hablar de SLA ni disponibilidad, un decimal no es porcentaje
    assert clasificar("¿Cuántas horas de caída tiene un sistema con 2,5 servidores?").tipo == "rag"


def test_numero_entero_suelto_no_es_porcentaje():
    # "3 réplicas" no debe convertirse en un componente de 3 %
    d = clasificar("Tengo 3 réplicas de 99 % cada una, ¿qué disponibilidad tengo?")
    assert d.argumentos == {"componentes": [99.0, 99.0, 99.0]}


def test_registra_la_regla():
    assert clasificar("¿Cuánto downtime permite 99,9 %?").regla == "tool.downtime_permitido"
    assert clasificar("¿Qué es Zero Trust?").regla == "rag.por_defecto"
