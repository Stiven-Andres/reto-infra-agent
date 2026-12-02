"""Bot de Telegram del agente (Telegram Bot API, long polling).

Long polling: el bot le pregunta periódicamente a Telegram si hay mensajes nuevos.
No necesita dominio, IP pública ni certificado HTTPS (a diferencia de un webhook).

Mientras el modelo genera (en CPU puede tardar decenas de segundos), el bot reenvía
la acción "escribiendo…" cada 4 s: Telegram la muestra solo unos 5 s por envío.

Uso:
    python -m bot.telegram_bot
Variables de entorno (.env): TELEGRAM_BOT_TOKEN, y opcionalmente ALLOWED_CHAT_IDS
(lista separada por comas) para restringir quién puede usar el bot.

Sin TELEGRAM_BOT_TOKEN el contenedor no se cae: queda en "modo sin Telegram", esperando, para
que el agente se pueda evaluar desde la terminal (docker compose exec bot python -m agente.cli ...).
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import logging
import os
import re
import signal
import threading
from datetime import datetime, timezone

from dotenv import load_dotenv
from telegram import Update
from telegram.error import Conflict
from telegram.constants import ChatAction, ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from agente.agente import Agente
from agente.generador import GeneradorOllama
from rag.recuperador import Recuperador

load_dotenv()
logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)  # no registrar cada consulta a la API (incluye el token en la URL)
log = logging.getLogger("bot")

INTERVALO_TYPING_S = 4
MAX_MENSAJE = 4000  # Telegram admite 4096 caracteres por mensaje

BIENVENIDA = (
    "Hola. Soy un asistente de Infraestructura de TI.\n\n"
    "• Respondo preguntas citando el material del curso y fuentes técnicas "
    "(sistemas distribuidos, disponibilidad, balanceo, observabilidad, FinOps, seguridad, CAP, documentación, IaC).\n"
    "• Calculo disponibilidad y SLA: componentes en serie o en paralelo, caída permitida, MTTF/MTTR y cumplimiento.\n\n"
    "Ejemplos:\n"
    "– ¿Qué diferencia hay entre RBAC y ABAC?\n"
    "– ¿Cuántos minutos al mes permite un SLA de 99,95 %?\n\n"
    "Usa /nueva para empezar una conversación nueva."
)


def _chats_permitidos() -> set[int] | None:
    valor = os.getenv("ALLOWED_CHAT_IDS", "").strip()
    return {int(x) for x in valor.split(",") if x.strip()} if valor else None


def _id_conversacion(chat_id: int) -> str:
    """Seudónimo del chat para las trazas: no se guarda el identificador real de Telegram."""
    return "tg-" + hashlib.sha256(str(chat_id).encode()).hexdigest()[:10]


def _id_conversacion_actual(chat_id: int, datos_chat: dict) -> str:
    """Seudónimo del chat + marca de inicio de la conversación actual (cambia con /nueva)."""
    if "inicio_conversacion" not in datos_chat:
        datos_chat["inicio_conversacion"] = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{_id_conversacion(chat_id)}-{datos_chat['inicio_conversacion']}"


def a_html(texto: str) -> str:
    """Convierte el **negrita** del modelo a HTML de Telegram y escapa el resto del texto."""
    seguro = html.escape(texto)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", seguro)


def _partir(texto: str) -> list[str]:
    return [texto[i:i + MAX_MENSAJE] for i in range(0, len(texto), MAX_MENSAJE)] or [""]


async def _mantener_typing(contexto: ContextTypes.DEFAULT_TYPE, chat_id: int, listo: asyncio.Event) -> None:
    while not listo.is_set():
        await contexto.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        try:
            await asyncio.wait_for(listo.wait(), timeout=INTERVALO_TYPING_S)
        except asyncio.TimeoutError:
            pass


MENSAJE_SIN_TELEGRAM = (
    "TELEGRAM_BOT_TOKEN está vacío: Telegram desactivado (modo sin Telegram). "
    "El agente se puede probar desde la terminal con: "
    "docker compose exec bot python -m agente.cli \"¿Qué es el teorema CAP?\"")
MENSAJE_CONFLICTO = (
    "Telegram rechazó la conexión: este token ya está en uso en otro servidor "
    "(solo un servidor puede escuchar cada bot). Use el token de un bot propio, creado con @BotFather.")


async def error(update: object, contexto: ContextTypes.DEFAULT_TYPE) -> None:
    """Registra cualquier excepción no controlada sin detener el bot."""
    if isinstance(contexto.error, Conflict):
        log.error(MENSAJE_CONFLICTO)
        return
    log.error("Error procesando una actualización de Telegram", exc_info=contexto.error)


def esperar_sin_telegram(detener: threading.Event | None = None) -> None:
    """Modo sin Telegram: deja el contenedor en pie (para usar agente.cli) hasta que Docker lo detenga."""
    log.warning(MENSAJE_SIN_TELEGRAM)
    detener = detener or threading.Event()
    # Python como proceso 1 del contenedor ignora SIGTERM si no hay manejador: sin esto,
    # "docker compose down" esperaría 10 s y lo mataría a la fuerza.
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: detener.set())
    detener.wait()


async def inicio(update: Update, contexto: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(BIENVENIDA)


async def nueva(update: Update, contexto: ContextTypes.DEFAULT_TYPE) -> None:
    """/nueva: empieza una conversación nueva (nuevo identificador en las trazas, sin memoria previa)."""
    agente: Agente = contexto.bot_data["agente"]
    anterior = _id_conversacion_actual(update.effective_chat.id, contexto.chat_data)
    agente.ultima_operacion.pop(anterior, None)
    contexto.chat_data.pop("inicio_conversacion", None)
    _id_conversacion_actual(update.effective_chat.id, contexto.chat_data)
    await update.message.reply_text("Listo, empezamos una conversación nueva.")


async def mensaje(update: Update, contexto: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    permitidos = contexto.bot_data["permitidos"]
    if permitidos is not None and chat_id not in permitidos:
        await update.message.reply_text("Este bot es de uso restringido.")
        return

    pregunta = update.message.text.strip()
    agente: Agente = contexto.bot_data["agente"]
    listo = asyncio.Event()
    typing = asyncio.create_task(_mantener_typing(contexto, chat_id, listo))
    try:
        # El agente es bloqueante (modelo en CPU): se ejecuta en un hilo para no congelar el bot.
        conversacion = _id_conversacion_actual(chat_id, contexto.chat_data)
        respuesta = await asyncio.to_thread(agente.responder, pregunta, conversacion)
        texto = respuesta.texto
    except Exception:
        log.exception("Error respondiendo")
        texto = "Ocurrió un error al generar la respuesta. Intenta de nuevo en un momento."
    finally:
        listo.set()
        await typing

    for parte in _partir(texto):
        await update.message.reply_text(a_html(parte), parse_mode=ParseMode.HTML)


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        esperar_sin_telegram()
        return

    log.info("Cargando recuperador y generador…")
    app = Application.builder().token(token).build()
    app.bot_data["agente"] = Agente(Recuperador(), GeneradorOllama())
    app.bot_data["permitidos"] = _chats_permitidos()
    app.add_handler(CommandHandler(["start", "ayuda"], inicio))
    app.add_handler(CommandHandler("nueva", nueva))
    # Solo mensajes nuevos: Telegram también envía las ediciones de mensajes, que no traen
    # update.message (error observado al editar un mensaje). Las ediciones se ignoran.
    app.add_handler(MessageHandler(filters.UpdateType.MESSAGE & filters.TEXT & ~filters.COMMAND, mensaje))
    app.add_error_handler(error)
    log.info("Bot iniciado con long polling. Ctrl+C para detener.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
