"""Telegram Bot API client (direct HTTPS, no extra SDK needed).

Compliance note: only call get_file_information for *metadata* on
authorized files. Do NOT download Telegram media for AI/ML training or
inference — see documentation/SAFETY_AND_COMPLIANCE.md. The ingestion
module stores message references/metadata only.
"""
import requests
from flask import current_app, has_app_context
import os


def _token():
    if has_app_context():
        return current_app.config.get("TELEGRAM_BOT_TOKEN", "")
    return os.getenv("TELEGRAM_BOT_TOKEN", "")


def _base():
    token = _token()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    return f"https://api.telegram.org/bot{token}"


def get_bot_information():
    r = requests.get(f"{_base()}/getMe", timeout=15)
    r.raise_for_status()
    return r.json()


def get_file_information(file_id):
    """Metadata only (file_path, file_size). Intentionally no download."""
    r = requests.get(f"{_base()}/getFile", params={"file_id": file_id}, timeout=15)
    r.raise_for_status()
    return r.json()


def send_notification(chat_id, message):
    """Send a private message. Bots can only message users who pressed /start."""
    r = requests.post(
        f"{_base()}/sendMessage",
        json={"chat_id": chat_id, "text": message},
        timeout=15,
    )
    r.raise_for_status()
    return r.json()


def set_webhook(webhook_url, secret_token, allowed_updates=None):
    r = requests.post(
        f"{_base()}/setWebhook",
        json={
            "url": webhook_url,
            "secret_token": secret_token,
            "allowed_updates": allowed_updates
            or ["message", "channel_post", "edited_channel_post", "edited_message"],
        },
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def delete_webhook(drop_pending=False):
    r = requests.post(
        f"{_base()}/deleteWebhook",
        json={"drop_pending_updates": bool(drop_pending)},
        timeout=15,
    )
    r.raise_for_status()
    return r.json()


def get_updates(offset=None, timeout=30):
    """Long-polling fallback for local development (see scripts/poll_updates.py)."""
    params = {"timeout": timeout, "allowed_updates": ["message", "channel_post", "edited_channel_post", "edited_message"]}
    if offset is not None:
        params["offset"] = offset
    r = requests.get(f"{_base()}/getUpdates", params=params, timeout=timeout + 10)
    r.raise_for_status()
    return r.json()
