"""
This module contains the core bot setup, including the application, handlers, and startup logic.
"""

from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
)
from handlers import commands, callbacks, suggestion_flow

def create_bot_application(bot_token: str, db_path: str) -> Application:
    """
    Builds the Telegram bot application, registers all handlers, and sets up bot_data.
    """
    application = ApplicationBuilder().token(bot_token).build()

    # Store the database path in the application context for access in handlers
    application.bot_data['db_path'] = db_path

    # --- Conversation Handler for Suggestion Flow ---
    # --- Register handlers ---
    application.add_handler(CommandHandler("start", commands.start))
    application.add_handler(CommandHandler("help", commands.help_command))
    application.add_handler(CommandHandler("delete", commands.delete_command))

    # Handlers for main menu buttons
    application.add_handler(MessageHandler(filters.Regex('^▶️ Предложить$'), commands.offer_suggestion))
    application.add_handler(MessageHandler(filters.Regex('^📁 Мои предложки$'), commands.my_suggestions))
    application.add_handler(MessageHandler(filters.Regex('^➕ Создать предложку$'), suggestion_flow.start_suggestion_flow))

    # A generic message handler to capture user replies for our manual state machine
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, suggestion_flow.handle_generic_text))
    application.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, suggestion_flow.handle_generic_file))

    # General callback handler for all inline buttons
    application.add_handler(CallbackQueryHandler(callbacks.callback_router))
    application.add_handler(CallbackQueryHandler(callbacks.handle_final_delete_session, pattern=r"final_delete_session"))

    return application
