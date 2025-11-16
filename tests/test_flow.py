"""
Tests for the main user flows, using mocked Telegram objects.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from telegram import Update, User, Message, Chat
from telegram.ext import ConversationHandler, Application, ContextTypes

from handlers import suggestion_flow, commands

# --- Fixtures and Mocks ---

@pytest.fixture
def mock_application():
    """Fixture to create a mocked Application object."""
    app = MagicMock(spec=Application)
    app.bot = AsyncMock()
    app.bot_data = {'db_path': ':memory:'} # Use in-memory DB for flow tests
    return app

@pytest.fixture
def mock_context(mock_application):
    """Fixture to create a mocked ContextTypes.DEFAULT_TYPE object."""
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.application = mock_application
    context.bot = mock_application.bot
    context.bot_data = mock_application.bot_data
    context.user_data = {}
    return context

def create_mock_update(text: str, user: User) -> Update:
    """Helper to create a mocked Update object."""
    message = MagicMock(spec=Message)
    message.text = text
    message.from_user = user
    message.chat = MagicMock(spec=Chat)
    message.chat.id = user.id
    message.reply_text = AsyncMock()
    
    update = MagicMock(spec=Update)
    update.effective_user = user
    update.message = message
    return update

# --- Tests ---

@pytest.mark.asyncio
@patch('handlers.suggestion_flow.db', new_callable=AsyncMock)
async def test_start_suggestion_flow_starts_conversation(mock_db, mock_context):
    """
    Test that the entry point for the suggestion flow correctly starts the conversation.
    """
    user = User(id=1, first_name="Test", is_bot=False, username="testuser")
    update = create_mock_update("▶️ Предложить", user)

    # Call the handler
    next_state = await suggestion_flow.start_suggestion_flow(update, mock_context)

    # Assertions
    update.message.reply_text.assert_called_once()
    assert "С кем вы хотите создать предложку?" in update.message.reply_text.call_args.kwargs['text']
    assert next_state == suggestion_flow.CHOOSE_PARTNER


@pytest.mark.asyncio
@patch('handlers.suggestion_flow.db', new_callable=AsyncMock)
async def test_handle_partner_choice_self_error(mock_db, mock_context):
    """
    Test that a user cannot start a session with themselves.
    """
    user = User(id=1, first_name="Test", is_bot=False, username="testuser")
    update = create_mock_update("@testuser", user)

    # Call the handler
    next_state = await suggestion_flow.handle_partner_choice(update, mock_context)
    
    # Assertions
    update.message.reply_text.assert_called_once_with("❌ Нельзя создать предложку с самим собой. Выберите другого пользователя.")
    assert next_state == suggestion_flow.CHOOSE_PARTNER


@pytest.mark.asyncio
@patch('handlers.suggestion_flow.db', new_callable=AsyncMock)
async def test_handle_partner_choice_new_session(mock_db, mock_context):
    """
    Test creating a new session with a valid partner.
    """
    # Mock DB responses
    mock_db.get_or_create_user.return_value = 1 # initiator's ID
    mock_db.get_user_by_username.return_value = {'id': 2, 'tg_id': 222, 'username': 'partner'}
    mock_db.execute.return_value.fetchone.return_value = None # No existing session
    mock_db.create_session.return_value = 101 # New session ID

    user = User(id=1, first_name="Test", is_bot=False, username="testuser")
    update = create_mock_update("@partner", user)

    # Call the handler
    next_state = await suggestion_flow.handle_partner_choice(update, mock_context)

    # Assertions
    # Check that a request was sent to the partner
    mock_context.bot.send_message.assert_called_once()
    assert mock_context.bot.send_message.call_args.kwargs['chat_id'] == 222
    assert "Новый запрос на предложку" in mock_context.bot.send_message.call_args.kwargs['text']
    
    # Check confirmation message to initiator
    update.message.reply_text.assert_called_once()
    assert "Ваш запрос на создание предложки отправлен" in update.message.reply_text.call_args.kwargs['text']
    
    assert next_state == ConversationHandler.END


@pytest.mark.asyncio
@patch('handlers.suggestion_flow.db', new_callable=AsyncMock)
async def test_handle_suggestion_content_url(mock_db, mock_context):
    """
    Test adding a URL suggestion to an active session.
    """
    # Setup context
    mock_context.user_data['suggestion_session_id'] = 101
    mock_context.user_data['suggestion_partner_username'] = 'partner'
    
    # Mock DB
    mock_db.get_suggestion_count_for_session.return_value = 5
    mock_db.get_or_create_user.return_value = 1

    user = User(id=1, first_name="Test", is_bot=False, username="testuser")
    update = create_mock_update("https://www.youtube.com/watch?v=dQw4w9WgXcQ", user)

    # Call handler
    next_state = await suggestion_flow.handle_suggestion_content(update, mock_context)

    # Assertions
    mock_db.add_suggestion.assert_called_once_with(
        mock_db, 101, 1, 'url', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', None
    )
    update.message.reply_text.assert_called_once()
    assert "Ваше предложение успешно добавлено" in update.message.reply_text.call_args.kwargs['text']
    assert next_state == ConversationHandler.END
    assert 'suggestion_session_id' not in mock_context.user_data # user_data should be cleaned up