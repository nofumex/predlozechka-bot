"""
Handlers for all callback queries from inline keyboards.
"""
import aiosqlite
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

import storage.db as db
import templates.messages as messages
from utils.callback_helper import parse_callback_data, create_callback_data
from handlers.commands import my_suggestions
import handlers.suggestion_flow

# --- Constants ---
SESSIONS_PER_PAGE = 6

# --- Main Callback Router ---

async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Routes callback queries to the appropriate handler function based on the 'action'.
    """
    query = update.callback_query
    await query.answer()
    
    data = parse_callback_data(query.data)
    action = data.get("action")

    if action == "confirm_session":
        await handle_confirm_session(query, context, data)
    elif action == "reject_session":
        await handle_reject_session(query, context, data)
    elif action == "list_sessions":
        await handle_list_sessions_pagination(query, context, data)
    elif action == "view_session":
        await handle_view_suggestion(query, context, data)
    elif action == "delete_suggestion":
        await handle_delete_suggestion(query, context, data)
    elif action == "add_suggestion_to_session":
        await handle_add_suggestion_to_session(query, context, data)
    elif action == "start_flow_with":
        await handle_start_flow_with(query, context, data)
    elif action == "watch_suggestion_video":
        await handle_watch_suggestion_video(query, context, data)
    elif action == "list_suggestions_to_delete":
        await handle_list_suggestions_to_delete(query, context, data)
    elif action == "confirm_delete_suggestion":
        await handle_confirm_delete_suggestion(query, context, data)
    elif action == "cancel_delete_suggestion":
        await handle_cancel_delete_suggestion(query, context, data)
    elif action == "select_session_to_delete_suggestion":
        await handle_select_session_to_delete_suggestion(query, context, data)
    elif action == "select_session_to_delete_session":
        await handle_select_session_to_delete_session(query, context, data)
    elif action == "confirm_delete_session_prompt":
        await handle_confirm_delete_session_prompt(query, context, data)
    elif action == "cancel_delete_session":
        await handle_cancel_delete_session(query, context, data)
    elif action == "final_delete_session":
        await handle_final_delete_session(query, context, data)


# --- Session Confirmation Handlers ---

async def handle_confirm_session(query, context, data):
    session_id = data.get("session_id")
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        session = await db.get_session_by_id(conn, session_id)
        if not session or session['status'] != 'pending':
            await query.edit_message_text("Эта сессия больше не активна.", reply_markup=None)
            return

        await db.update_session_status(conn, session_id, 'active')

        # Correctly fetch user data
        cursor = await conn.execute("SELECT tg_id, username FROM users WHERE id = ?", (session['user_a_id'],))
        initiator_row = await cursor.fetchone()
        initiator_tg_id, initiator_username = initiator_row if initiator_row else (None, "Unknown")

        cursor = await conn.execute("SELECT username FROM users WHERE id = ?", (session['user_b_id'],))
        target_username_row = await cursor.fetchone()
        target_username = target_username_row[0] if target_username_row else "Unknown"

    await query.edit_message_text(messages.session_confirmed_to_target(initiator_username), parse_mode=ParseMode.HTML, reply_markup=None)
    await context.bot.send_message(chat_id=initiator_tg_id, text=messages.session_confirmed_to_initiator(target_username), parse_mode=ParseMode.HTML)


async def handle_reject_session(query, context, data):
    session_id = data.get("session_id")
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        session = await db.get_session_by_id(conn, session_id)
        if not session or session['status'] != 'pending':
            await query.edit_message_text("Эта сессия больше не активна.", reply_markup=None)
            return
            
        await db.update_session_status(conn, session_id, 'rejected')
        
        cursor = await conn.execute("SELECT tg_id, username FROM users WHERE id = ?", (session['user_a_id'],))
        initiator_row = await cursor.fetchone()
        initiator_tg_id, initiator_username = initiator_row if initiator_row else (None, "Unknown")

        cursor = await conn.execute("SELECT username FROM users WHERE id = ?", (session['user_b_id'],))
        target_username_row = await cursor.fetchone()
        target_username = target_username_row[0] if target_username_row else "Unknown"

    await query.edit_message_text(messages.session_rejected_by_you(initiator_username), parse_mode=ParseMode.HTML, reply_markup=None)
    await context.bot.send_message(chat_id=initiator_tg_id, text=messages.session_rejected_to_initiator(target_username), parse_mode=ParseMode.HTML)

# --- Pagination and Viewing Handlers ---

async def handle_list_sessions_pagination(query, context, data):
    page = data.get("page", 0)
    user_id = query.from_user.id
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        db_user_id = await db.get_or_create_user(conn, user_id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, db_user_id)

    start_index = page * SESSIONS_PER_PAGE
    end_index = start_index + SESSIONS_PER_PAGE
    
    keyboard = []
    for session in sessions[start_index:end_index]:
        button = InlineKeyboardButton(
            f"@{session['partner_username']}",
            callback_data=create_callback_data("view_session", session_id=session['session_id'], offset=-1)
        )
        keyboard.append([button])
    
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("◀️", callback_data=create_callback_data("list_sessions", page=page-1)))
    if end_index < len(sessions):
        nav_buttons.append(InlineKeyboardButton("▶️", callback_data=create_callback_data("list_sessions", page=page+1)))

    if nav_buttons:
        keyboard.append(nav_buttons)

    await query.edit_message_text(
        text=messages.my_suggestions_menu_header(),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def handle_view_suggestion(query, context, data):
    session_id = data.get("session_id")
    offset = data.get("offset", -1) # -1 means view the latest

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        suggestions = await db.get_suggestions_for_session(conn, session_id)

    if not suggestions:
        await query.edit_message_text(messages.no_suggestions_in_session(), reply_markup=None)
        return

    total = len(suggestions)
    if offset == -1: # If viewing for the first time, show the last one
        offset = total - 1
    
    current_suggestion = suggestions[offset]

    # Navigation and action buttons
    keyboard = []
    nav_row = []
    if offset > 0:
        nav_row.append(InlineKeyboardButton("◀️ Предыдущее", callback_data=create_callback_data("view_session", session_id=session_id, offset=offset-1)))
    if offset < total - 1:
        nav_row.append(InlineKeyboardButton("▶️ Следующее", callback_data=create_callback_data("view_session", session_id=session_id, offset=offset+1)))
    if nav_row:
        keyboard.append(nav_row)

    action_row = [
        InlineKeyboardButton("➕ Предложить", callback_data=create_callback_data("add_suggestion_to_session", session_id=session_id))
    ]
    if current_suggestion['content_type'] == 'file':
        action_row.insert(0, InlineKeyboardButton("▶️ Смотреть", callback_data=create_callback_data("watch_suggestion_video", suggestion_id=current_suggestion['id'])))
    # Allow deletion only if the current user is the sender
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, query.from_user.id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
    if current_suggestion['sender_id'] == user_db_id:
        action_row.append(InlineKeyboardButton("🗑️ Удалить", callback_data=create_callback_data("delete_suggestion", suggestion_id=current_suggestion['id'], session_id=session_id, offset=offset)))
    
    keyboard.append(action_row)

    await query.edit_message_text(
        text=messages.view_suggestion_message(current_suggestion, offset + 1, total),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=False if current_suggestion['content_type'] == 'url' else True
    )

async def handle_delete_suggestion(query, context, data):
    suggestion_id = data.get("suggestion_id")
    session_id = data.get("session_id")
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, query.from_user.id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
        
        # Verify ownership
        cursor = await conn.execute("SELECT sender_id FROM suggestions WHERE id = ?", (suggestion_id,))
        suggestion = await cursor.fetchone()
        if not suggestion or suggestion[0] != user_db_id:
            await context.bot.answer_callback_query(query.id, text=messages.suggestion_delete_error(), show_alert=True)
            return
            
        await db.delete_suggestion(conn, suggestion_id, user_db_id)

    await context.bot.answer_callback_query(query.id, text=messages.suggestion_deleted())
    
    # Refresh the view. Try to stay on the same page or move back if it was the last item.
    current_offset = data.get("offset", 0)
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        new_count = await db.get_suggestion_count_for_session(conn, session_id)
    
    new_offset = max(0, min(current_offset, new_count - 1))
    
    # Create a new mocked query object to refresh the view
    class MockQuery:
        def __init__(self, message):
            self.message = message
            self.from_user = query.from_user
        async def answer(self):
            pass
        async def edit_message_text(self, *args, **kwargs):
            return await self.message.edit_text(*args, **kwargs)

    await handle_view_suggestion(MockQuery(query.message), context, {"action": "view_session", "session_id": session_id, "offset": new_offset})

async def handle_add_suggestion_to_session(query, context, data):
    """Starts the suggestion flow for an existing session."""
    session_id = data.get("session_id")
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        session = await db.get_session_by_id(conn, session_id)
        # Determine the partner in the session
        user_db_id = await db.get_or_create_user(conn, query.from_user.id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
        partner_id = session['user_a_id'] if session['user_b_id'] == user_db_id else session['user_b_id']
        cursor = await conn.execute("SELECT * FROM users WHERE id = ?", (partner_id,))
        partner = await cursor.fetchone()
        partner_username = partner[2] # username is the 3rd column

    context.user_data['suggestion_partner_id'] = partner_id
    context.user_data['suggestion_partner_username'] = partner_username
    context.user_data['suggestion_session_id'] = session_id
    
    sent_message = await query.message.reply_text(
        text=messages.ask_for_suggestion_content(partner_username),
        parse_mode=ParseMode.HTML
    )
    context.user_data['state'] = 'awaiting_suggestion_content'
    context.user_data['last_prompt_message_id'] = sent_message.message_id
    # No return SUGGESTION_FLOW here, as we are now managing state manually

async def handle_start_flow_with(query, context, data):
    """
    Handles the callback when a user selects an existing session to add a suggestion to.
    """
    partner_id = data.get("partner_id")
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        # Get partner's username
        cursor = await conn.execute("SELECT username FROM users WHERE id = ?", (partner_id,))
        partner_username = (await cursor.fetchone())[0]

        # Find the session
        user_db_id = await db.get_or_create_user(conn, query.from_user.id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
        
        cursor = await conn.execute(
            "SELECT id FROM sessions WHERE (user_a_id = ? AND user_b_id = ?) OR (user_a_id = ? AND user_b_id = ?)",
            (user_db_id, partner_id, partner_id, user_db_id)
        )
        session_row = await cursor.fetchone()
        session_id = session_row[0]

    context.user_data['suggestion_session_id'] = session_id
    context.user_data['suggestion_partner_username'] = partner_username
    context.user_data['state'] = 'awaiting_suggestion_content' # Crucial: set the state

    # Delete the previous message to keep the chat clean
    try:
        await query.message.delete()
    except Exception:
        pass # Ignore if message is already deleted
    
    sent_message = await context.bot.send_message(
        chat_id=query.from_user.id,
        text=messages.ask_for_suggestion_content(partner_username),
        parse_mode=ParseMode.HTML
    )
    context.user_data['last_prompt_message_id'] = sent_message.message_id
    # No return SUGGESTION_FLOW here, as we are now managing state manually


async def handle_watch_suggestion_video(query, context, data):
    suggestion_id = data.get("suggestion_id")
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        suggestion = await db.get_suggestion_by_id(conn, suggestion_id)
        
    if suggestion and suggestion['content_type'] == 'file':
        try:
            await context.bot.send_video(
                chat_id=query.message.chat_id,
                video=suggestion['content'],
                caption=suggestion.get('caption')
            )
        except Exception as e:
            await context.bot.send_message(chat_id=query.message.chat_id, text=f"Не удалось загрузить видео. Возможно, оно было удалено. {e}")
    else:
        await context.bot.answer_callback_query(query.id, text="Это не видеофайл или предложение удалено.", show_alert=True)


async def handle_list_suggestions_to_delete(query, context, data):
    session_id = data.get("session_id")
    user_id = query.from_user.id

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        db_user_id = await db.get_or_create_user(conn, user_id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
        suggestions = await db.get_suggestions_for_session(conn, session_id)
        
        # Get partner username for display
        session = await db.get_session_by_id(conn, session_id)
        partner_id = session['user_a_id'] if session['user_b_id'] == db_user_id else session['user_b_id']
        partner = await db.get_user_by_id(conn, partner_id)
        partner_username = partner['username']

    if not suggestions:
        await query.edit_message_text(messages.no_suggestions_in_session_to_delete(partner_username), reply_markup=None, parse_mode=ParseMode.HTML)
        return

    keyboard = []
    for suggestion in suggestions:
        if suggestion['sender_id'] == db_user_id: # Only allow deleting own suggestions
            button_text = f"🗑️ {suggestion['content'][:30]}..." if len(suggestion['content']) > 30 else f"🗑️ {suggestion['content']}"
            keyboard.append([InlineKeyboardButton(
                button_text,
                callback_data=create_callback_data("confirm_delete_suggestion", suggestion_id=suggestion['id'], session_id=session_id)
            )])
    
    if not keyboard:
        await query.edit_message_text(messages.no_own_suggestions_to_delete(partner_username), reply_markup=None, parse_mode=ParseMode.HTML)
        return

    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data=create_callback_data("list_sessions"))]) # Go back to session list

    await query.edit_message_text(
        text=messages.select_suggestion_to_delete(partner_username),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )

async def handle_confirm_delete_suggestion(query, context, data):
    suggestion_id = data.get("suggestion_id")
    session_id = data.get("session_id")
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, query.from_user.id, query.from_user.username, query.from_user.first_name, query.from_user.last_name)
        
        # Verify ownership (again, for safety)
        cursor = await conn.execute("SELECT sender_id FROM suggestions WHERE id = ?", (suggestion_id,))
        suggestion = await cursor.fetchone()
        if not suggestion or suggestion[0] != user_db_id:
            await context.bot.answer_callback_query(query.id, text=messages.suggestion_delete_error(), show_alert=True)
            return

        # Get partner's tg_id to send confirmation request
        session = await db.get_session_by_id(conn, session_id)
        partner_db_id = session['user_a_id'] if session['user_b_id'] == user_db_id else session['user_b_id']
        partner_tg_id = (await db.get_user_by_id(conn, partner_db_id))['tg_id']
        
        # Store deletion request in user_data for two-sided confirmation
        context.bot_data[f"delete_request_{session_id}_{suggestion_id}"] = {
            "initiator_tg_id": query.from_user.id,
            "partner_tg_id": partner_tg_id,
            "suggestion_id": suggestion_id,
            "session_id": session_id,
            "initiator_message_id": query.message.message_id # To update later
        }

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Подтвердить удаление", callback_data=create_callback_data("final_delete_suggestion", suggestion_id=suggestion_id, session_id=session_id, confirm="yes"))],
        [InlineKeyboardButton("❌ Отменить", callback_data=create_callback_data("final_delete_suggestion", suggestion_id=suggestion_id, session_id=session_id, confirm="no"))]
    ])
    
    # Send confirmation to partner
    await context.bot.send_message(
        chat_id=partner_tg_id,
        text=messages.request_delete_suggestion(query.from_user.username),
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML
    )
    await query.edit_message_text(messages.waiting_for_partner_delete_confirmation(), reply_markup=None)


async def handle_cancel_delete_suggestion(query, context, data):
    session_id = data.get("session_id")
    suggestion_id = data.get("suggestion_id")

    # Remove the pending delete request
    request_key = f"delete_request_{session_id}_{suggestion_id}"
    if request_key in context.bot_data:
        del context.bot_data[request_key]
    
    await query.edit_message_text(messages.delete_suggestion_cancelled(), reply_markup=None)


async def handle_final_delete_suggestion(query, context, data):
    suggestion_id = data.get("suggestion_id")
    session_id = data.get("session_id")
    confirm = data.get("confirm")
    
    request_key = f"delete_request_{session_id}_{suggestion_id}"
    delete_request = context.bot_data.get(request_key)

    if not delete_request:
        await query.edit_message_text(messages.delete_request_expired(), reply_markup=None)
        return

    initiator_tg_id = delete_request['initiator_tg_id']
    partner_tg_id = delete_request['partner_tg_id']
    initiator_message_id = delete_request['initiator_message_id']
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, initiator_tg_id, None, None, None) # Get user_db_id for deletion
        
        if confirm == "yes":
            await db.delete_suggestion(conn, suggestion_id, user_db_id)
            await query.edit_message_text(messages.suggestion_deleted_by_partner(query.from_user.username), reply_markup=None)
            await context.bot.edit_message_text(
                chat_id=initiator_tg_id,
                message_id=initiator_message_id,
                text=messages.suggestion_deleted_confirmed(query.from_user.username),
                parse_mode=ParseMode.HTML
            )
        else:
            await query.edit_message_text(messages.suggestion_delete_rejected(query.from_user.username), reply_markup=None)
            await context.bot.edit_message_text(
                chat_id=initiator_tg_id,
                message_id=initiator_message_id,
                text=messages.suggestion_delete_rejected_by_partner(query.from_user.username),
                parse_mode=ParseMode.HTML
            )
    
    del context.bot_data[request_key] # Clean up request
    
    # Refresh the view for the initiator
    # This part is tricky as the original message might be gone. We'll send a new one.
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        new_count = await db.get_suggestion_count_for_session(conn, session_id)
    
    new_offset = max(0, new_count - 1)

    # Create a new mocked query object to refresh the view
    class MockQuery:
        def __init__(self, chat_id, from_user):
            self.message = type('obj', (object,), {'chat_id': chat_id, 'message_id': None})() # Dummy message object
            self.from_user = from_user
        async def answer(self):
            pass
        async def edit_message_text(self, *args, **kwargs):
            # This should ideally update the message, but since we are sending a new one, this is a placeholder
            pass
    
    # Send a new message to the initiator with the updated session view
    # For simplicity, we'll just send them back to their session list.
    await context.bot.send_message(
        chat_id=initiator_tg_id,
        text=messages.my_suggestions_menu_header(),
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Вернуться к предложкам", callback_data=create_callback_data("list_sessions"))]
        ]),
        parse_mode=ParseMode.HTML
    )


async def handle_select_session_to_delete_suggestion(query, context, data):
    user = query.from_user
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_db_id)

    if not sessions:
        await query.edit_message_text(messages.no_active_sessions_to_delete(), reply_markup=None)
        return

    keyboard = []
    for session in sessions:
        button = InlineKeyboardButton(
            f"@{session['partner_username']}",
            callback_data=create_callback_data("list_suggestions_to_delete", session_id=session['session_id'])
        )
        keyboard.append([button])

    await query.edit_message_text(
        text=messages.select_session_for_suggestion_deletion(),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def handle_select_session_to_delete_session(query, context, data):
    user = query.from_user
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_db_id)

    if not sessions:
        await query.edit_message_text(messages.no_active_sessions_to_delete(), reply_markup=None)
        return

    keyboard = []
    for session in sessions:
        button = InlineKeyboardButton(
            f"@{session['partner_username']}",
            callback_data=create_callback_data("confirm_delete_session_prompt", session_id=session['session_id'])
        )
        keyboard.append([button])

    await query.edit_message_text(
        text=messages.select_session_for_full_deletion(),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def handle_confirm_delete_session_prompt(query, context, data):
    session_id = data.get("session_id")
    user = query.from_user

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        session = await db.get_session_by_id(conn, session_id)

        if not session or (session['user_a_id'] != user_db_id and session['user_b_id'] != user_db_id):
            await context.bot.answer_callback_query(query.id, text=messages.session_delete_error(), show_alert=True)
            return
        
        partner_db_id = session['user_a_id'] if session['user_b_id'] == user_db_id else session['user_b_id']
        partner_info = await db.get_user_by_id(conn, partner_db_id)
        if not partner_info:
            await context.bot.answer_callback_query(query.id, text="Ошибка: информация о партнере не найдена.", show_alert=True)
            return
        partner_tg_id = partner_info['tg_id']
        partner_username = partner_info['username']

        context.bot_data[f"delete_session_request_{session_id}"] = {
            "initiator_tg_id": user.id,
            "partner_tg_id": partner_tg_id,
            "session_id": session_id,
            "initiator_message_id": query.message.message_id
        }

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Подтвердить удаление", callback_data=create_callback_data("final_delete_session", session_id=session_id, confirm="yes"))],
        [InlineKeyboardButton("❌ Отменить", callback_data=create_callback_data("final_delete_session", session_id=session_id, confirm="no"))]
    ])

    await context.bot.send_message(
        chat_id=partner_tg_id,
        text=messages.request_delete_session(user.username, partner_username),
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML
    )
    await query.edit_message_text(messages.waiting_for_partner_session_delete_confirmation(), reply_markup=None)


async def handle_cancel_delete_session(query, context, data):
    session_id = data.get("session_id")
    request_key = f"delete_session_request_{session_id}"
    if request_key in context.bot_data:
        del context.bot_data[request_key]
    await query.edit_message_text(messages.delete_session_cancelled(), reply_markup=None)


async def handle_final_delete_session(query, context, data):
    session_id = data.get("session_id")
    confirm = data.get("confirm")

    request_key = f"delete_session_request_{session_id}"
    delete_request = context.bot_data.get(request_key)

    if not delete_request:
        await query.edit_message_text(messages.delete_session_request_expired(), reply_markup=None)
        return

    initiator_tg_id = delete_request['initiator_tg_id']
    initiator_message_id = delete_request['initiator_message_id']
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        if confirm == "yes":
            print(f"DEBUG: Attempting to delete session {session_id}") # Debug print
            await db.delete_session(conn, session_id)
            await query.edit_message_text(messages.session_deleted_by_partner(query.from_user.username), reply_markup=None)
            await context.bot.edit_message_text(
                chat_id=initiator_tg_id,
                message_id=initiator_message_id,
                text=messages.session_deleted_confirmed(query.from_user.username),
                parse_mode=ParseMode.HTML
            )
        else:
            await query.edit_message_text(messages.session_delete_rejected(query.from_user.username), reply_markup=None)
            await context.bot.edit_message_text(
                chat_id=initiator_tg_id,
                message_id=initiator_message_id,
                text=messages.session_delete_rejected_by_partner(query.from_user.username),
                parse_mode=ParseMode.HTML
            )
    
    del context.bot_data[request_key] # Clean up request


async def handle_select_session_to_delete_suggestion(query, context, data):
    user = query.from_user
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_db_id)

    if not sessions:
        await query.edit_message_text(messages.no_active_sessions_to_delete(), reply_markup=None)
        return

    keyboard = []
    for session in sessions:
        button = InlineKeyboardButton(
            f"@{session['partner_username']}",
            callback_data=create_callback_data("list_suggestions_to_delete", session_id=session['session_id'])
        )
        keyboard.append([button])

    await query.edit_message_text(
        text=messages.select_session_for_suggestion_deletion(),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def handle_select_session_to_delete_session(query, context, data):
    user = query.from_user
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        sessions = await db.get_active_sessions_for_user(conn, user_db_id)

    if not sessions:
        await query.edit_message_text(messages.no_active_sessions_to_delete(), reply_markup=None)
        return

    keyboard = []
    for session in sessions:
        button = InlineKeyboardButton(
            f"@{session['partner_username']}",
            callback_data=create_callback_data("confirm_delete_session_prompt", session_id=session['session_id'])
        )
        keyboard.append([button])

    await query.edit_message_text(
        text=messages.select_session_for_full_deletion(),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML
    )


async def handle_confirm_delete_session(query, context, data):
    session_id = data.get("session_id")
    user = query.from_user

    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        user_db_id = await db.get_or_create_user(conn, user.id, user.username, user.first_name, user.last_name)
        session = await db.get_session_by_id(conn, session_id)

        if not session or (session['user_a_id'] != user_db_id and session['user_b_id'] != user_db_id):
            await context.bot.answer_callback_query(query.id, text=messages.session_delete_error(), show_alert=True)
            return
        
        partner_db_id = session['user_a_id'] if session['user_b_id'] == user_db_id else session['user_b_id']
        partner_tg_id = (await db.get_user_by_id(conn, partner_db_id))['tg_id']
        partner_username = (await db.get_user_by_id(conn, partner_db_id))['username']

        context.bot_data[f"delete_session_request_{session_id}"] = {
            "initiator_tg_id": user.id,
            "partner_tg_id": partner_tg_id,
            "session_id": session_id,
            "initiator_message_id": query.message.message_id
        }

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Подтвердить удаление", callback_data=create_callback_data("final_delete_session", session_id=session_id, confirm="yes"))],
        [InlineKeyboardButton("❌ Отменить", callback_data=create_callback_data("final_delete_session", session_id=session_id, confirm="no"))]
    ])

    await context.bot.send_message(
        chat_id=partner_tg_id,
        text=messages.request_delete_session(user.username, partner_username),
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML
    )
    await query.edit_message_text(messages.waiting_for_partner_session_delete_confirmation(), reply_markup=None)


async def handle_cancel_delete_session(query, context, data):
    session_id = data.get("session_id")
    request_key = f"delete_session_request_{session_id}"
    if request_key in context.bot_data:
        del context.bot_data[request_key]
    await query.edit_message_text(messages.delete_session_cancelled(), reply_markup=None)


async def handle_final_delete_session(query, context, data):
    session_id = data.get("session_id")
    confirm = data.get("confirm")

    request_key = f"delete_session_request_{session_id}"
    delete_request = context.bot_data.get(request_key)

    if not delete_request:
        await query.edit_message_text(messages.delete_session_request_expired(), reply_markup=None)
        return

    initiator_tg_id = delete_request['initiator_tg_id']
    initiator_message_id = delete_request['initiator_message_id']
    
    async with aiosqlite.connect(context.bot_data['db_path']) as conn:
        if confirm == "yes":
            await db.delete_session(conn, session_id)
            await query.edit_message_text(messages.session_deleted_by_partner(query.from_user.username), reply_markup=None)
            await context.bot.edit_message_text(
                chat_id=initiator_tg_id,
                message_id=initiator_message_id,
                text=messages.session_deleted_confirmed(query.from_user.username),
                parse_mode=ParseMode.HTML
            )
        else:
            await query.edit_message_text(messages.session_delete_rejected(query.from_user.username), reply_markup=None)
            await context.bot.edit_message_text(
                chat_id=initiator_tg_id,
                message_id=initiator_message_id,
                text=messages.session_delete_rejected_by_partner(query.from_user.username),
                parse_mode=ParseMode.HTML
            )
    
    del context.bot_data[request_key] # Clean up request