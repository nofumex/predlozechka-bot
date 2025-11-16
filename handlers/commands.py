"""
Handlers for basic commands and main menu buttons.
"""
import aiosqlite
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

import storage.db as db
import templates.messages as messages
from utils.callback_helper import create_callback_data

# --- Constants for Conversation States ---
SUGGESTION_FLOW = range(1)

# --- Main Menu Keyboard ---
def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Returns the main menu keyboard."""
    keyboard = [
        [KeyboardButton("▶️ Предложить")],
        [KeyboardButton("📁 Мои предложки"), KeyboardButton("➕ Создать предложку")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# --- Command Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /start command.
    Greets the user, registers them in the database, and shows the main menu.
    """
    user = update.effective_user
    if not user:
        return

    # Get or create user in the database
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        await db.get_or_create_user(
            db=conn,
            tg_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )

    await update.message.reply_text(
        text=messages.start_message(user.first_name),
        reply_markup=get_main_menu_keyboard(),
        parse_mode=ParseMode.HTML
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles the /help command."""
    await update.message.reply_text(
        text=messages.help_message(),
        parse_mode=ParseMode.HTML,
        reply_markup=get_main_menu_keyboard()
    )

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Cancels the current conversation (e.g., suggestion flow).
    """
    await update.message.reply_text(
        messages.action_cancelled(),
        reply_markup=get_main_menu_keyboard()
    )
    return ConversationHandler.END


async def my_suggestions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the 'My Suggestions' button.
    Displays a paginated list of active sessions.
    """
    user = update.effective_user
    if not user:
        return
        
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_id)

    if not sessions:
        await update.message.reply_text(messages.no_active_sessions())
        return

    # For simplicity, we'll start with page 0. Pagination logic will be in callbacks.py
    page = 0
    items_per_page = 6
    
    start_index = page * items_per_page
    end_index = start_index + items_per_page
    
    keyboard = []
    for session in sessions[start_index:end_index]:
        button = InlineKeyboardButton(
            f"@{session['partner_username']}",
            callback_data=create_callback_data("view_session", session_id=session['session_id'], offset=-1)
        )
        keyboard.append([button])
    
    # Pagination buttons
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("◀️", callback_data=create_callback_data("list_sessions", page=page-1)))
    if end_index < len(sessions):
        nav_buttons.append(InlineKeyboardButton("▶️", callback_data=create_callback_data("list_sessions", page=page+1)))

    if nav_buttons:
        keyboard.append(nav_buttons)

    await update.message.reply_text(
        text=messages.my_suggestions_menu_header(),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )

async def offer_suggestion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the 'Offer' button. Displays a list of active sessions to add content to.
    """
    user = update.effective_user
    if not user:
        return

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_id)

    if not sessions:
        await update.message.reply_text("У вас нет активных предложек. Создайте новую, нажав «➕ Создать предложку».")
        return

    keyboard = []
    for session in sessions:
        callback_data = create_callback_data("add_suggestion_to_session", session_id=session['session_id'])
        keyboard.append([InlineKeyboardButton(f"@{session['partner_username']}", callback_data=callback_data)])

    await update.message.reply_text(
        "В какую предложку вы хотите добавить контент?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /delete command.
    Offers the user options to delete a suggestion or an entire session.
    """
    user = update.effective_user
    if not user:
        return

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_id)

    if not sessions:
        await update.message.reply_text("У вас нет активных предложек, из которых можно было бы удалить что-либо.")
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🗑️ Удалить предложение", callback_data=create_callback_data("select_session_to_delete_suggestion"))],
        [InlineKeyboardButton("❌ Удалить предложку целиком", callback_data=create_callback_data("select_session_to_delete_session"))]
    ])

    await update.message.reply_text(
        "Что вы хотите удалить?",
        reply_markup=keyboard
    )


# --- Conversation Fallback Wrappers ---

async def offer_suggestion_fallback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Wrapper for offer_suggestion to be used as a fallback, ending any active conversation."""
    await offer_suggestion(update, context)
    return ConversationHandler.END

