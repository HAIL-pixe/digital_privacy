"""Local-development alternative to webhooks: long-poll getUpdates and feed
every update through the same ingestion pipeline (services.telegram_ingestion).
    python scripts/poll_updates.py        (Ctrl-C to stop)
Note: getUpdates and webhooks are mutually exclusive — if a webhook is set,
Telegram will not deliver updates to getUpdates."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()

from app import create_app  # noqa: E402  (creates app + DB tables for the ingestion helpers)
from services.telegram_service import get_updates  # noqa: E402
from services.telegram_ingestion import process_update  # noqa: E402

if __name__ == "__main__":
    app = create_app()
    offset = None
    print("Polling Telegram updates… Ctrl-C to stop.")
    with app.app_context():
        while True:
            try:
                data = get_updates(offset=offset, timeout=30)
            except Exception as exc:
                print("poll error:", exc); time.sleep(5); continue
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                print(process_update(update))
