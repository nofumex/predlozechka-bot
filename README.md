# Telegram Suggestion Bot

A Telegram bot for suggesting videos to watch together with a friend.

## Features

-   **Suggestion Sessions**: Create private suggestion sessions between two users.
-   **Confirmation Flow**: A user must confirm a session before it becomes active.
-   **Content Queue**: Add video URLs (YouTube, Vimeo, etc.) or send video files directly to a shared queue.
-   **Browse Suggestions**: Navigate through the suggestion history with inline keyboards.
-   **Pagination**: Paginated lists for active sessions and suggestion history.
-   **Secure**: Stores only Telegram `file_id` for videos, not the files themselves.

## Project Structure

```
├─ .env.example
├─ .gitignore
├─ README.md
├─ requirements.txt
├─ main.py
├─ bot.py
├─ handlers/
│   ├─ commands.py
│   ├─ suggestion_flow.py
│   └─ callbacks.py
├─ storage/
│   ├─ db.py
│   └─ models.py
├─ templates/
│   └─ messages.py
├─ utils/
│   ├─ validators.py
│   └─ callback_helper.py
├─ tests/
│   ├─ test_db.py
│   └─ test_flow.py
└─ .vscode/
   ├─ launch.json
   └─ tasks.json
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone <repository_url>
cd suggestion_bot
```

### 2. Create a virtual environment

**On macOS and Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**On Windows:**

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the root directory by copying the example file:

```bash
cp .env.example .env
```

Now, open the `.env` file and add your Telegram Bot Token. You can get a token by talking to [@BotFather](https://t.me/BotFather) on Telegram.

```ini
# .env
BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
DATABASE_URL="storage/suggestions.db"
```

### 5. Run the bot

```bash
python main.py
```

The bot should now be running and responding to messages on Telegram.

## VS Code Configuration

This project includes recommended VS Code settings for easier development:

-   **`.vscode/launch.json`**: Allows you to run and debug the bot directly from the "Run and Debug" panel (F5).
-   **`.vscode/tasks.json`**: Provides a task to quickly install dependencies. You can run it from the Command Palette (`Ctrl+Shift+P` or `Cmd+Shift+P`) by typing `Tasks: Run Task` and selecting `Install Dependencies`.

### Recommended Extensions

-   [Python](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
-   [Pylance](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance)
-   [GitLens](https://marketplace.visualstudio.com/items?itemName=eamodio.gitlens)
