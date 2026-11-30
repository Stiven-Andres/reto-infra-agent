"""Tests de las funciones auxiliares del bot (sin conectarse a Telegram)."""

from bot.telegram_bot import MAX_MENSAJE, _id_conversacion, _id_conversacion_actual, _partir, a_html


def test_id_conversacion_actual_estable_y_reiniciable():
    datos = {}
    a = _id_conversacion_actual(123, datos)
    assert a == _id_conversacion_actual(123, datos) and a.startswith(_id_conversacion(123) + "-")
    datos.pop("inicio_conversacion")             # lo que hace /nueva
    datos["inicio_conversacion"] = "otra-marca"
    assert _id_conversacion_actual(123, datos) != a


def test_negrita_a_html_y_escape():
    assert a_html("**SLA** < 99 % & más") == "<b>SLA</b> &lt; 99 % &amp; más"


def test_texto_sin_markdown_queda_igual():
    assert a_html("Fuentes: [1] C2, diapositiva 12") == "Fuentes: [1] C2, diapositiva 12"


def test_partir_mensajes_largos():
    partes = _partir("x" * (MAX_MENSAJE * 2 + 10))
    assert len(partes) == 3 and all(len(p) <= MAX_MENSAJE for p in partes)


def test_id_conversacion_es_seudonimo_estable():
    assert _id_conversacion(123456) == _id_conversacion(123456)
    assert "123456" not in _id_conversacion(123456)
