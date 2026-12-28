"""In-app notifications + optional Telegram DM (only if the user started the bot)."""
import logging

from . import db

log = logging.getLogger(__name__)


def create_notification(user_id, event_id, message):
    return db.execute(
        "INSERT INTO telegram_notifications (user_id, event_id, message) VALUES (?, ?, ?)",
        (user_id, event_id, message),
    )


def notify_user(user, event, message):
    """Store an in-app notification; also DM via Telegram if possible. Never raises."""
    nid = create_notification(user["user_id"], event.get("event_id"), message)
    chat_id = user.get("telegram_chat_id")
    if chat_id:
        try:
            from .telegram_service import send_notification

            send_notification(chat_id, message)
        except Exception as exc:  # bot not started / token missing / network
            log.info("Telegram DM not sent (in-app notification kept): %s", exc)
    return nid
