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


# ---------------------------------------------------------------- sin token / token en uso

import asyncio  # noqa: E402
import logging  # noqa: E402
import threading  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from telegram.error import Conflict  # noqa: E402

import bot.telegram_bot as tb  # noqa: E402


def test_sin_token_no_se_cae_y_queda_en_modo_sin_telegram(monkeypatch):
    """Sin TELEGRAM_BOT_TOKEN el contenedor no debe reiniciarse en bucle: queda en espera."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    llamado = []
    monkeypatch.setattr(tb, "esperar_sin_telegram", lambda: llamado.append(True))
    tb.main()  # no lanza SystemExit
    assert llamado == [True]


def test_esperar_sin_telegram_termina_al_detener(caplog):
    detener = threading.Event()
    hilo = threading.Thread(target=tb.esperar_sin_telegram, args=(detener,))
    with caplog.at_level(logging.WARNING, logger="bot"):
        hilo.start()
        detener.set()
        hilo.join(timeout=2)
    assert not hilo.is_alive()
    assert "modo sin Telegram" in caplog.text and "agente.cli" in caplog.text


def test_conflicto_de_token_se_explica_en_espanol(caplog):
    contexto = SimpleNamespace(error=Conflict("terminated by other getUpdates request"))
    with caplog.at_level(logging.ERROR, logger="bot"):
        asyncio.run(tb.error(None, contexto))
    assert "ya está en uso en otro servidor" in caplog.text
    assert "Traceback" not in caplog.text
