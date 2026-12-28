"""Verify your bot token:  python scripts/check_bot.py
Prints the bot username/id only — never prints the token."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()
from services.telegram_service import get_bot_information

if __name__ == "__main__":
    if not os.getenv("TELEGRAM_BOT_TOKEN"):
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set in .env")
    info = get_bot_information()
    result = info.get("result", {})
    print("OK — bot:", result.get("username"), "| id:", result.get("id"), "| name:", result.get("first_name"))
