"""
Manual state machine logic for the suggestion creation flow using user_data.
"""
import aiosqlite
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

import storage.db as db
import templates.messages as messages
from utils.callback_helper import create_callback_data # Import create_callback_data
from utils.validators import is_valid_url
from handlers.commands import get_main_menu_keyboard

# --- State Definitions (managed in user_data) ---
# context.user_data['state'] can be:
# 'awaiting_partner_username'
# 'awaiting_suggestion_content'

# --- Maximums ---
MAX_SUGGESTIONS_PER_SESSION = 30

# --- Entry Point ---

async def start_suggestion_flow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Starts the flow for creating a new suggestion.
    Sets the user's state to 'awaiting_partner_username'.
    """
    # Clean up any previous state
    context.user_data.clear()
    
    context.user_data['state'] = 'awaiting_partner_username'
    await update.message.reply_text(
        text=messages.ask_for_partner_username(),
        parse_mode=ParseMode.HTML
    )

# --- Generic Handlers ---

async def handle_generic_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles all text messages, routing based on user_data state."""
    state = context.user_data.get('state')

    if state == 'awaiting_partner_username':
        await handle_partner_choice(update, context)
    elif state == 'awaiting_suggestion_content':
        if is_valid_url(update.message.text):
            await handle_suggestion_content(update, context, 'url', update.message.text, update.message.caption)
        else:
            await update.message.reply_text("Это не похоже на корректную ссылку. Пожалуйста, отправьте ссылку на видео или видеофайл.")
    else:
        # If no state, ignore or send a generic message
        await update.message.reply_text(
            "Не совсем понимаю, что вы имеете в виду. Воспользуйтесь кнопками меню.",
            reply_markup=get_main_menu_keyboard()
        )

async def handle_generic_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles all file messages, routing based on user_data state."""
    state = context.user_data.get('state')

    if state == 'awaiting_suggestion_content':
        file = update.message.video or update.message.document
        await handle_suggestion_content(update, context, 'file', file.file_id, update.message.caption)
    else:
        await update.message.reply_text(
            "Я не ожидал получить файл сейчас. Воспользуйтесь кнопками меню.",
            reply_markup=get_main_menu_keyboard()
        )


# --- Logic Functions ---

async def handle_partner_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Processes the partner's username, creates a pending session, and notifies the target user.
    """
    user = update.effective_user
    partner_username = update.message.text.strip()

    if not partner_username.startswith('@'):
        await update.message.reply_text("Неверный формат. Пожалуйста, введите юзернейм, начиная с @.")
        return

    if partner_username.lower() == f"@{user.username.lower()}":
        await update.message.reply_text(messages.self_suggestion_error())
        return

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        initiator_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        partner = await db.get_user_by_username(conn, partner_username)

        if not partner:
            await update.message.reply_text(messages.user_not_found(partner_username), parse_mode=ParseMode.HTML)
            context.user_data.clear() # End flow
            return
        
        partner_id = partner['id']
        
        if 'tg_id' not in partner or not partner['tg_id']:
            await update.message.reply_text(messages.partner_tg_id_not_found(partner_username), parse_mode=ParseMode.HTML)
            context.user_data.clear()
            return
        
        # Simplified check for existing session
        cursor = await conn.execute(
            "SELECT id, status FROM sessions WHERE (user_a_id = ? AND user_b_id = ?) OR (user_a_id = ? AND user_b_id = ?)",
            (initiator_id, partner_id, partner_id, initiator_id)
        )
        existing_session = await cursor.fetchone()

        if existing_session:
            session_id, status = existing_session
            if status == 'active':
                context.user_data['state'] = 'awaiting_suggestion_content'
                context.user_data['suggestion_session_id'] = session_id
                context.user_data['suggestion_partner_username'] = partner_username
                await update.message.reply_text(messages.ask_for_suggestion_content(partner_username), parse_mode=ParseMode.HTML)
                return
            else: # pending or rejected - delete old session permanently and create a new one
                await db.delete_session_permanently(conn, session_id) # Permanently delete old session and its suggestions
                # No message here, as we will proceed to create a new session request below.
        
        # Create new pending session
        new_session_id = await db.create_session(conn, initiator_id, partner_id)

        # Notify initiator
        await update.message.reply_text(messages.session_request_sent(partner_username), parse_mode=ParseMode.HTML)

        # Notify target user
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Подтвердить", callback_data=create_callback_data("confirm_session", session_id=new_session_id))],
            [InlineKeyboardButton("❌ Отклонить", callback_data=create_callback_data("reject_session", session_id=new_session_id))]
        ])
        await context.bot.send_message(
            chat_id=partner['tg_id'],
            text=messages.session_request_received(user.username),
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )

    context.user_data.clear() # End the flow

async def handle_suggestion_content(update: Update, context: ContextTypes.DEFAULT_TYPE, content_type: str, content_value: str, caption: str):
    """
    Adds the suggestion to the database.
    """
    user = update.effective_user
    session_id = context.user_data.get('suggestion_session_id')
    partner_username = context.user_data.get('suggestion_partner_username')

    if not session_id:
        context.user_data.clear()
        return

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        count = await db.get_suggestion_count_for_session(conn, session_id)
        if count >= MAX_SUGGESTIONS_PER_SESSION:
            await update.message.reply_text(
                messages.max_suggestions_reached_error(MAX_SUGGESTIONS_PER_SESSION),
                reply_markup=get_main_menu_keyboard()
            )
        else:
            sender_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
            await db.add_suggestion(conn, session_id, sender_id, content_type, content_value, caption)
            await update.message.reply_text(
                messages.suggestion_added(partner_username),
                parse_mode=ParseMode.HTML,
                reply_markup=get_main_menu_keyboard()
            )

    context.user_data.clear() # End the flow