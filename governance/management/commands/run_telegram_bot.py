"""Arranca el bot de Telegram de Agro Governance.

    python manage.py run_telegram_bot
"""

from django.core.management.base import BaseCommand
from django.conf import settings
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

from governance.telegram_handlers import (
    ayuda,
    callback_no_apto,
    catalogo,
    handle_document,
    lotes,
    registro,
    start,
    ultimo,
)


class Command(BaseCommand):
    help = "Inicia el bot de Telegram de auditoría de gobernanza agroindustrial."

    def handle(self, *args, **options):
        token = settings.TELEGRAM_BOT_TOKEN
        if not token:
            self.stderr.write(self.style.ERROR(
                "TELEGRAM_BOT_TOKEN no está configurado. Define la variable en .env "
                "(token de @BotFather) y vuelve a intentar."
            ))
            return

        application = Application.builder().token(token).build()
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("ayuda", ayuda))
        application.add_handler(CommandHandler("ultimo", ultimo))
        application.add_handler(CommandHandler("lotes", lotes))
        application.add_handler(CommandHandler("registro", registro))
        application.add_handler(CommandHandler("catalogo", catalogo))
        application.add_handler(CallbackQueryHandler(callback_no_apto, pattern=r"^noapto:\d+$"))
        application.add_handler(MessageHandler(filters.Document.ALL, handle_document))

        self.stdout.write(self.style.SUCCESS("Bot de Telegram iniciado. Esperando mensajes…"))
        application.run_polling()
