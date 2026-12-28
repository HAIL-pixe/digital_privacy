"""Register the webhook (needs a public HTTPS URL):
    python scripts/set_webhook.py --url https://your-domain.com/telegram/webhook
Local dev alternative: use a tunnel (e.g. ngrok/cloudflared) to expose port 5000,
or use getUpdates polling via scripts/poll_updates.py instead."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()
from services.telegram_service import set_webhook

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True, help="Public HTTPS webhook URL")
    args = ap.parse_args()
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    if not secret:
        raise SystemExit("TELEGRAM_WEBHOOK_SECRET is not set in .env")
    print(set_webhook(args.url, secret))
