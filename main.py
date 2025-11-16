"""
Main entry point for the Telegram Suggestion Bot.
"""
import asyncio
import os
import logging
from dotenv import load_dotenv

from bot import create_bot_application
from storage.db import init_db

# --- Logging Setup ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def main():
    """
    Main function to set up and run the bot.
    """
    # Load environment variables from .env file
    load_dotenv()

    bot_token = os.getenv("BOT_TOKEN")
    database_url = os.getenv("DATABASE_URL", "storage/suggestions.db")

    if not bot_token:
        logger.error("FATAL: BOT_TOKEN environment variable not set.")
        return

    # Initialize the database
    await init_db(database_url)

    # Create and run the bot application
    application = create_bot_application(bot_token, database_url)

    # Run the bot until the user presses Ctrl-C
    await application.initialize()
    await application.start()
    await application.updater.start_polling()

    # Keep the script running
    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}", exc_info=True)