"""
Templates for messages sent by the bot.
Uses HTML for formatting.
"""
from typing import Dict, Any, List, Optional

# --- General Messages ---

def start_message(first_name: str) -> str:
    """Welcome message for new and returning users."""
    return (
        f"<b>👋 Привет, {first_name}!</b>\n\n"
        "Я бот «Предложка» — место для обмена идеями видео для совместного просмотра.\n\n"
        "Вы можете:\n"
        "▶️ <b>Предложить</b> — отправить ссылку или видео в предложку с другом.\n"
        "📁 <b>Мои предложки</b> — посмотреть, что уже предложили вы и вам."
    )

def help_message() -> str:
    """Help message with bot commands and description."""
    return (
        "<b>ℹ️ Справка по боту «Предложка»</b>\n\n"
        "Этот бот помогает вести списки видео-предложений между двумя пользователями.\n\n"
        "<b>Основные команды:</b>\n"
        "/start - Показать главное меню\n"
        "/help - Показать это сообщение\n"
        "/cancel - Отменить текущее действие\n\n"
        "<b>Как это работает:</b>\n"
        "1. Нажмите <b>▶️ Предложить</b>, чтобы начать.\n"
        "2. Выберите пользователя, с которым хотите создать предложку.\n"
        "3. Пользователь должен подтвердить ваш запрос.\n"
        "4. После подтверждения вы можете отправлять друг другу ссылки на видео или сами видеофайлы.\n"
        "5. Все предложения можно посмотреть в разделе <b>📁 Мои предложки</b>."
    )

def action_cancelled() -> str:
    """Confirmation that the current action was cancelled."""
    return "✅ Действие отменено."

# --- Suggestion Flow ---

def ask_for_partner_username() -> str:
    """Asks the user to provide the username of the person they want to start a session with."""
    return (
        "С кем вы хотите создать предложку?\n\n"
        "<i>Пожалуйста, введите юзернейм пользователя в формате <code>@username</code> или выберите из списка активных предложек.</i>"
    )

def user_not_found(username: str) -> str:
    """Message when the specified user has not used the bot before."""
    return (
        f"⚠️ Пользователь <code>{username}</code> пока не пользуется ботом.\n\n"
        "<i>Я попробую отправить ему приглашение. Запрос будет создан, как только он примет приглашение и подтвердит сессию.</i>"
    )

def session_request_sent(username: str) -> str:
    """Confirmation that a session request has been sent."""
    return f"✅ Ваш запрос на создание предложки отправлен пользователю <code>{username}</code>. Ожидаем подтверждения."

def session_request_received(username: str) -> str:
    """Message sent to the target user to confirm or reject a session."""
    return f"<b>❗️Новый запрос на предложку</b>\n\nПользователь <code>{username}</code> хочет создать с вами совместную предложку. Разрешить?"

def session_confirmed_to_initiator(username: str) -> str:
    """Message to the initiator when the session is confirmed."""
    return f"✅ Пользователь <code>{username}</code> подтвердил ваш запрос! Теперь вы можете обмениваться предложениями."

def session_confirmed_to_target(username: str) -> str:
    """Message to the target user after they confirm the session."""
    return f"✅ Вы подтвердили предложку с <code>{username}</code>. Начинайте предлагать!"

def session_rejected_to_initiator(username: str) -> str:
    """Message to the initiator when the session is rejected."""
    return f"❌ Пользователь <code>{username}</code> отклонил ваш запрос на создание предложки."

def session_rejected_by_you(username: str) -> str:
    """Confirmation after the user rejects a session."""
    return f"❌ Вы отклонили запрос от <code>{username}</code>."

def self_suggestion_error() -> str:
    """Error message when a user tries to start a session with themselves."""
    return "❌ Нельзя создать предложку с самим собой. Выберите другого пользователя."

def ask_for_suggestion_content(username: str) -> str:
    """Asks the user to send the content for their suggestion."""
    return f"Отлично! Теперь отправьте ссылку на видео или сам видеофайл, чтобы добавить его в предложку с <code>{username}</code>."

def suggestion_added(username: str) -> str:
    """Confirmation that the suggestion was successfully added."""
    return f"✅ Ваше предложение успешно добавлено в предложку с <code>{username}</code>."

def max_suggestions_reached_error(limit: int) -> str:
    """Error message when the suggestion limit for a session is reached."""
    return f"⚠️ В этой предложке достигнут лимит в <b>{limit}</b> предложений. Удалите старые, чтобы добавить новые."

# --- Viewing Suggestions ---

def my_suggestions_menu_header() -> str:
    """Header for the list of active suggestion sessions."""
    return "<b>📁 Мои предложки</b>\n\n<i>Выберите пользователя, чтобы посмотреть вашу с ним историю предложений.</i>"

def no_active_sessions() -> str:
    """Message shown when the user has no active sessions."""
    return "ℹ️ У вас пока нет активных предложек. Начните новую, нажав «➕ Создать предложку."

def view_suggestion_message(suggestion: Dict[str, Any], current: int, total: int) -> str:
    """Formats a single suggestion for viewing."""
    header = f"<b>Предложение {current} из {total}</b>\n"
    sender = f"<i>Отправитель:</i> <code>@{suggestion['sender_username']}</code>\n"
    
    content_line = ""
    if suggestion['content_type'] == 'url':
        content_line = f"🔗 <b>Ссылка:</b> {suggestion['content']}\n"
    elif suggestion['content_type'] == 'file':
        content_line = "🎬 <b>Видеофайл</b> (см. ниже)\n"
        
    caption_line = ""
    if suggestion.get('caption'):
        caption_line = f"<i>Подпись:</i> {suggestion['caption']}\n"

    timestamp = f"<i>Добавлено:</i> <code>{suggestion['created_at'][:16]}</code>"

    return f"{header}{sender}{content_line}{caption_line}\n{timestamp}"


def no_suggestions_in_session() -> str:
    """Message if a session has no suggestions yet."""
    return "ℹ️ В этой предложке пока пусто. Самое время что-нибудь добавить!"

def suggestion_deleted() -> str:
    """Confirmation that a suggestion has been deleted."""
    return "🗑️ Предложение удалено."

def suggestion_delete_error() -> str:
    """Error if user tries to delete a suggestion they didn't send."""
    return "❌ Вы можете удалять только свои собственные предложения."

def select_suggestion_to_delete(partner_username: str) -> str:
    """Asks the user to select a suggestion to delete."""
    return f"Выберите предложение для удаления из предложки с <code>{partner_username}</code>:"

def no_suggestions_in_session_to_delete(partner_username: str) -> str:
    """Message if a session has no suggestions to delete."""
    return f"ℹ️ В предложке с <code>{partner_username}</code> пока нет предложений, которые можно удалить."

def no_own_suggestions_to_delete(partner_username: str) -> str:
    """Message if a session has no own suggestions to delete."""
    return f"ℹ️ В предложке с <code>{partner_username}</code> у вас нет предложений, которые можно удалить."

def request_delete_suggestion(initiator_username: str) -> str:
    """Message to partner requesting confirmation for suggestion deletion."""
    return f"Пользователь <code>@{initiator_username}</code> хочет удалить предложение из вашей совместной предложки. Разрешить?"

def waiting_for_partner_delete_confirmation() -> str:
    """Message to initiator while waiting for partner's confirmation."""
    return "Ожидаем подтверждения удаления от вашего партнера..."

def suggestion_deleted_by_partner(partner_username: str) -> str:
    """Message to partner after they confirm deletion."""
    return f"✅ Вы подтвердили удаление предложения. Оно было удалено из предложки."

def suggestion_deleted_confirmed(partner_username: str) -> str:
    """Message to initiator after partner confirms deletion."""
    return f"✅ Пользователь <code>@{partner_username}</code> подтвердил удаление предложения."

def suggestion_delete_rejected(partner_username: str) -> str:
    """Message to partner after they reject deletion."""
    return f"❌ Вы отклонили запрос на удаление предложения."

def suggestion_delete_rejected_by_partner(partner_username: str) -> str:
    """Message to initiator after partner rejects deletion."""
    return f"❌ Пользователь <code>@{partner_username}</code> отклонил запрос на удаление предложения."

def delete_request_expired() -> str:
    """Message when a delete request has expired or is invalid."""
    return "⚠️ Запрос на удаление устарел или недействителен."

def delete_suggestion_cancelled() -> str:
    """Message when the initiator cancels the delete request."""
    return "❌ Запрос на удаление отменен."

def existing_session_status(partner_username: str, status: str) -> str:
    """Message when a session already exists with a given status."""
    return f"У вас уже есть сессия с <code>{partner_username}</code> (статус: {status})."

def partner_tg_id_not_found(username: str) -> str:
    """Error message when the partner's Telegram ID cannot be retrieved."""
    return f"Ошибка: Не удалось получить Telegram ID пользователя <code>{username}</code>. Убедитесь, что пользователь взаимодействовал с ботом."

def pending_session_exists(partner_username: str) -> str:
    """Message when a pending session already exists with the partner."""
    return f"У вас уже есть ожидающая подтверждения предложка с <code>{partner_username}</code>. Дождитесь подтверждения или отмените запрос."

def rejected_session_exists(partner_username: str) -> str:
    """Message when a rejected session already exists with the partner."""
    return f"У вас уже была отклоненная предложка с <code>{partner_username}</code>. Вы можете попробовать создать новую."

def old_session_removed(partner_username: str, status: str) -> str:
    """Message when an old session is removed to create a new one."""
    return f"Существующая предложка с <code>{partner_username}</code> (статус: {status}) была удалена, и создана новая."

def partner_tg_id_not_found(username: str) -> str:
    """Error message when the partner's Telegram ID cannot be retrieved."""
    return f"Ошибка: Не удалось получить Telegram ID пользователя <code>{username}</code>. Убедитесь, что пользователь взаимодействовал с ботом."

def select_session_for_suggestion_deletion() -> str:
    """Asks the user to select a session to delete a suggestion from."""
    return "Из какой предложки вы хотите удалить предложение?"

def select_session_for_full_deletion() -> str:
    """Asks the user to select a session to delete entirely."""
    return "Какую предложку вы хотите удалить целиком? Это действие необратимо и удалит все предложения в ней."

def no_active_sessions_to_delete() -> str:
    """Message when the user has no active sessions to delete anything from."""
    return "У вас нет активных предложек, из которых можно было бы удалить что-либо."

def request_delete_session(initiator_username: str, target_username: str) -> str:
    """Message to partner requesting confirmation for session deletion."""
    return f"Пользователь <code>@{initiator_username}</code> хочет удалить предложку с <code>@{target_username}</code>. Это действие удалит все предложения в ней. Разрешить?"

def waiting_for_partner_session_delete_confirmation() -> str:
    """Message to initiator while waiting for partner's session deletion confirmation."""
    return "Ожидаем подтверждения удаления предложки от вашего партнера..."

def session_deleted_by_partner(partner_username: str) -> str:
    """Message to partner after they confirm session deletion."""
    return f"✅ Вы подтвердили удаление предложки с <code>@{partner_username}</code>. Она была удалена."

def session_deleted_confirmed(partner_username: str) -> str:
    """Message to initiator after partner confirms session deletion."""
    return f"✅ Пользователь <code>@{partner_username}</code> подтвердил удаление предложки. Она была удалена."

def session_delete_rejected(partner_username: str) -> str:
    """Message to partner after they reject session deletion."""
    return f"❌ Вы отклонили запрос на удаление предложки с <code>@{partner_username}</code>."

def session_delete_rejected_by_partner(partner_username: str) -> str:
    """Message to initiator after partner rejects session deletion."""
    return f"❌ Пользователь <code>@{partner_username}</code> отклонил запрос на удаление предложки."

def delete_session_request_expired() -> str:
    """Message when a session delete request has expired or is invalid."""
    return "⚠️ Запрос на удаление предложки устарел или недействителен."

def delete_session_cancelled() -> str:
    """Message when the initiator cancels the session delete request."""
    return "❌ Запрос на удаление предложки отменен."

def session_delete_error() -> str:
    """Error if user tries to delete a session they are not part of."""
    return "❌ Вы не можете удалить эту предложку."