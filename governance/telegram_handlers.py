"""Handlers y utilidades del bot de Telegram."""

import csv
import io
import logging
import time

from asgiref.sync import sync_to_async
from django.conf import settings
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.ext import ContextTypes

from governance.charts import risk_distribution_chart, top_rules_chart
from governance.models import UploadBatch, ValidationRecord
from governance.rules_engine.validator import REQUIRED_FIELDS, validate_row
from governance.views import VALIDATION_VERSION, _persist_batch

logger = logging.getLogger("governance.telegram_bot")

NO_APTO_CLASSES = ("NO_APTO_PARA_IA_O_B2B", "ERROR_PROCESAMIENTO")
URGENT_NO_APTO_RATIO = 0.20
PROGRESS_EDIT_INTERVAL_SEC = 2.0

WELCOME = (
    "*Agro Governance* — validación de descartes agroindustriales.\n\n"
    "Envía un archivo *.csv* como documento y recibirás el resumen, "
    "gráficas y enlaces al detalle en la web.\n\n"
    "*Comandos:*\n"
    "/ayuda — columnas requeridas del CSV\n"
    "/ultimo — tu último lote procesado\n"
    "/lotes — tus últimos 5 lotes\n"
    "/registro ID — buscar un registro\n"
    "/catalogo — reglas de gobernanza"
)

AYUDA = (
    "*Columnas requeridas del CSV*\n\n"
    "El archivo debe incluir al menos estas columnas:\n"
    + "\n".join(f"• `{field}`" for field in REQUIRED_FIELDS)
    + "\n\n"
    "Ejemplo de `intended_use`: animal\\_feed, food\\_ingredient, compost.\n"
    "Ejemplo de `material_type`: banana\\_peel, citrus\\_peel, coffee\\_pulp.\n\n"
    "Envía el CSV como *documento* (.csv), no como texto pegado."
)


def public_base_url() -> str:
    return settings.PUBLIC_BASE_URL.rstrip("/")


def progress_bar(current: int, total: int, width: int = 18) -> str:
    if total <= 0:
        return "░" * width
    filled = round(width * current / total)
    filled = min(width, max(0, filled))
    return "█" * filled + "░" * (width - filled)


def format_progress(current: int, total: int, filename: str, summary: dict) -> str:
    pct = round(100 * current / total) if total else 0
    confiable = summary.get("CONFIABLE", 0)
    revision = summary.get("REQUIERE_REVISION_HUMANA", 0)
    no_apto = summary.get("NO_APTO_PARA_IA_O_B2B", 0) + summary.get("ERROR_PROCESAMIENTO", 0)
    bar = progress_bar(current, total)
    return (
        f"*Procesando* `{filename}`\n\n"
        f"`{bar}` {pct}%\n"
        f"Registros: {current}/{total}\n\n"
        f"Confiable: {confiable} · Revisión: {revision} · No apto: {no_apto}"
    )


def format_batch_summary(batch: UploadBatch, summary: dict | None = None) -> str:
    summary = summary or batch.summary
    total = batch.total_records or 1
    confiable = summary.get("CONFIABLE", batch.confiable_count)
    revision = summary.get("REQUIERE_REVISION_HUMANA", batch.revision_count)
    no_apto = summary.get("NO_APTO_PARA_IA_O_B2B", 0) + summary.get("ERROR_PROCESAMIENTO", batch.no_apto_count)
    base = public_base_url()
    return (
        f"*Auditoría completada* — lote #{batch.id}\n\n"
        f"Archivo: `{batch.filename}`\n"
        f"Registros: *{batch.total_records}*\n"
        f"Confiable: *{confiable}* ({confiable / total:.0%})\n"
        f"Revisión: *{revision}* ({revision / total:.0%})\n"
        f"No apto: *{no_apto}* ({no_apto / total:.0%})\n\n"
        f"Resumen: {base}/batch/{batch.id}/"
    )


def batch_keyboard(batch_id: int) -> InlineKeyboardMarkup:
    base = public_base_url()
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Ver analítica", url=f"{base}/batch/{batch_id}/analitica/"),
            InlineKeyboardButton("Ver registros", url=f"{base}/batch/{batch_id}/registros/"),
        ],
        [
            InlineKeyboardButton("Solo no aptos", callback_data=f"noapto:{batch_id}"),
        ],
    ])


def urgent_alert_text(batch: UploadBatch, no_apto: int, total: int) -> str:
    ratio = no_apto / total if total else 0
    return (
        f"*Alerta — revisión urgente*\n\n"
        f"Lote #{batch.id} supera el umbral de riesgo ({URGENT_NO_APTO_RATIO:.0%}).\n"
        f"{no_apto} de {total} registros ({ratio:.0%}) no aptos para IA/B2B."
    )


@sync_to_async(thread_sensitive=True)
def get_last_batch_for_chat(chat_id: str) -> UploadBatch | None:
    return UploadBatch.objects.filter(telegram_chat_id=chat_id).first()


@sync_to_async(thread_sensitive=True)
def get_recent_batches_for_chat(chat_id: str, limit: int = 5) -> list[UploadBatch]:
    return list(UploadBatch.objects.filter(telegram_chat_id=chat_id)[:limit])


@sync_to_async(thread_sensitive=True)
def find_record_by_id(record_id: str) -> ValidationRecord | None:
    exact = ValidationRecord.objects.filter(record_id__iexact=record_id).select_related("batch").first()
    if exact:
        return exact
    return ValidationRecord.objects.filter(record_id__icontains=record_id).select_related("batch").first()


@sync_to_async(thread_sensitive=True)
def get_no_apto_records(batch_id: int, limit: int = 15) -> list[ValidationRecord]:
    return list(
        ValidationRecord.objects.filter(batch_id=batch_id, risk_class__in=NO_APTO_CLASSES)
        .order_by("-risk_score")[:limit]
    )


@sync_to_async(thread_sensitive=True)
def persist_telegram_batch(filename, results, chat_id, username):
    return _persist_batch(
        filename,
        "telegram",
        results,
        telegram_chat_id=chat_id,
        telegram_user=username,
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(WELCOME, parse_mode="Markdown")


async def ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(AYUDA, parse_mode="Markdown")


async def catalogo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from governance.rules_engine.rules import public_rule_catalog

    rules = public_rule_catalog()
    lines = [f"*{r['rule_id']}* ({r['severity']}) — {r['name']}" for r in rules]
    await update.message.reply_text(
        "*Catálogo de reglas de gobernanza:*\n\n" + "\n".join(lines),
        parse_mode="Markdown",
    )


async def ultimo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat:
        return
    batch = await get_last_batch_for_chat(str(chat.id))
    if not batch:
        await update.message.reply_text("No hay lotes procesados desde este chat todavía.")
        return
    await update.message.reply_text(
        format_batch_summary(batch),
        parse_mode="Markdown",
        reply_markup=batch_keyboard(batch.id),
    )


async def lotes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat:
        return
    batches = await get_recent_batches_for_chat(str(chat.id))
    if not batches:
        await update.message.reply_text("No hay lotes procesados desde este chat todavía.")
        return

    base = public_base_url()
    lines = []
    for batch in batches:
        lines.append(
            f"• *#{batch.id}* `{batch.filename}` — {batch.total_records} reg.\n"
            f"  {base}/batch/{batch.id}/"
        )
    await update.message.reply_text(
        "*Tus últimos lotes:*\n\n" + "\n\n".join(lines),
        parse_mode="Markdown",
    )


async def registro(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text(
            "Uso: /registro ID\nEjemplo: /registro AGR-00000001",
        )
        return

    record_id = context.args[0].strip()
    rec = await find_record_by_id(record_id)
    if not rec:
        await update.message.reply_text(f"No se encontró el registro `{record_id}`.", parse_mode="Markdown")
        return

    base = public_base_url()
    class_label = rec.risk_class.replace("_", " ").title()
    await update.message.reply_text(
        f"*Registro* `{rec.record_id}`\n\n"
        f"Clasificación: *{class_label}*\n"
        f"Score: *{rec.risk_score}*\n"
        f"Alertas de reglas: *{len(rec.rule_hits)}*\n"
        f"Lote: #{rec.batch_id} (`{rec.batch.filename}`)\n\n"
        f"Detalle: {base}/batch/{rec.batch_id}/registros/",
        parse_mode="Markdown",
    )


async def callback_no_apto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    try:
        batch_id = int(query.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await query.message.reply_text("No se pudo leer el lote solicitado.")
        return

    records = await get_no_apto_records(batch_id)
    if not records:
        await query.message.reply_text(f"Lote #{batch_id} no tiene registros clasificados como no aptos.")
        return

    lines = []
    for rec in records:
        lines.append(f"• `{rec.record_id}` — score {rec.risk_score} ({len(rec.rule_hits)} alertas)")

    extra = ""
    total_no_apto = await sync_to_async(
        ValidationRecord.objects.filter(batch_id=batch_id, risk_class__in=NO_APTO_CLASSES).count
    )()
    if total_no_apto > len(records):
        extra = f"\n\n_Mostrando {len(records)} de {total_no_apto} registros no aptos._"

    base = public_base_url()
    await query.message.reply_text(
        f"*Registros no aptos — lote #{batch_id}*\n\n"
        + "\n".join(lines)
        + extra
        + f"\n\nVer todos: {base}/batch/{batch_id}/registros/",
        parse_mode="Markdown",
    )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    document = update.message.document
    if not document or not document.file_name.lower().endswith(".csv"):
        await update.message.reply_text("Envía un archivo .csv válido como documento.")
        return

    tg_file = await document.get_file()
    file_bytes = await tg_file.download_as_bytearray()
    try:
        text = bytes(file_bytes).decode("utf-8-sig")
    except UnicodeDecodeError:
        text = bytes(file_bytes).decode("latin-1")

    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        await update.message.reply_text("El archivo no contiene filas procesables.")
        return

    chat = update.effective_chat
    user = update.effective_user
    chat_id = str(chat.id) if chat else None
    username = (user.username or user.first_name) if user else None

    total = len(rows)
    results = []
    summary = {"CONFIABLE": 0, "REQUIERE_REVISION_HUMANA": 0, "NO_APTO_PARA_IA_O_B2B": 0, "ERROR_PROCESAMIENTO": 0}

    progress_msg = await update.message.reply_text(
        format_progress(0, total, document.file_name, summary),
        parse_mode="Markdown",
    )

    step = max(1, total // 40)
    last_edit = time.monotonic()

    for idx, row in enumerate(rows, start=1):
        result = validate_row(row, idx - 1, VALIDATION_VERSION)
        results.append(result)
        summary[result["risk_class"]] = summary.get(result["risk_class"], 0) + 1

        now = time.monotonic()
        should_update = idx == total or idx % step == 0 or (now - last_edit) >= PROGRESS_EDIT_INTERVAL_SEC
        if should_update:
            try:
                await progress_msg.edit_text(
                    format_progress(idx, total, document.file_name, summary),
                    parse_mode="Markdown",
                )
                last_edit = now
            except Exception:
                logger.debug("No se pudo actualizar mensaje de progreso", exc_info=True)

    batch, persisted_summary = await persist_telegram_batch(
        document.file_name, results, chat_id, username
    )

    no_apto = (
        persisted_summary.get("NO_APTO_PARA_IA_O_B2B", 0)
        + persisted_summary.get("ERROR_PROCESAMIENTO", 0)
    )

    try:
        await progress_msg.edit_text(
            format_batch_summary(batch, persisted_summary),
            parse_mode="Markdown",
            reply_markup=batch_keyboard(batch.id),
        )
    except Exception:
        await update.message.reply_text(
            format_batch_summary(batch, persisted_summary),
            parse_mode="Markdown",
            reply_markup=batch_keyboard(batch.id),
        )

    if batch.total_records and (no_apto / batch.total_records) > URGENT_NO_APTO_RATIO:
        await update.message.reply_text(
            urgent_alert_text(batch, no_apto, batch.total_records),
            parse_mode="Markdown",
        )

    chart1 = risk_distribution_chart(batch.summary, as_bytes=True)
    chart2 = top_rules_chart(results, as_bytes=True)
    await update.message.reply_photo(InputFile(io.BytesIO(chart1), filename="distribucion_riesgo.png"))
    await update.message.reply_photo(InputFile(io.BytesIO(chart2), filename="top_reglas.png"))
