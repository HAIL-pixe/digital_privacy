"""Telegram update ingestion — the safety-critical boundary.

Rules enforced here (see documentation/SAFETY_AND_COMPLIANCE.md):
  * Only events from *registered, active* sources are stored.
  * Duplicate update_ids are ignored (UNIQUE constraint + pre-check).
  * Only message references + limited metadata are stored.
    Message text and media are NEVER downloaded or stored here, and
    Telegram data is NEVER passed to the AI models.
  * Events start as review_status='new'. Nothing is auto-classified
    as harmful; a human must review.
"""
import logging

from . import db
from .notification_service import notify_user

log = logging.getLogger(__name__)

_MESSAGE_KEYS = ("message", "channel_post", "edited_channel_post", "edited_message")


def detect_content_type(msg):
    if msg.get("photo"):
        return "photo"
    if msg.get("video") or msg.get("video_note"):
        return "video"
    doc = msg.get("document") or {}
    if str(doc.get("mime_type", "")).startswith("video/"):
        return "video"
    if msg.get("animation"):
        return "video"
    if msg.get("text") or msg.get("caption"):
        return "text"
    if doc:
        return "document"
    return "other"


def build_message_reference(chat, message_id):
    username = (chat.get("username") or "").lstrip("@")
    if username:
        return f"https://t.me/{username}/{message_id}"
    return f"telegram:{chat.get('id')}:{message_id}"


def _extract_message(update):
    for key in _MESSAGE_KEYS:
        if isinstance(update.get(key), dict):
            return update[key], key
    return None, None


def process_update(update):
    """Returns {'status': 'created'|'duplicate'|'ignored', ...}."""
    if not isinstance(update, dict) or update.get("update_id") is None:
        return {"status": "ignored", "reason": "missing_update_id"}

    update_id = update["update_id"]
    if db.fetch_one("SELECT event_id FROM telegram_events WHERE update_id=?", (update_id,)):
        return {"status": "duplicate", "update_id": update_id}

    msg, _kind = _extract_message(update)
    if not msg:
        return {"status": "ignored", "reason": "unsupported_update_type", "update_id": update_id}

    chat = msg.get("chat") or {}
    chat_id = str(chat.get("id", ""))
    message_id = msg.get("message_id")
    if not chat_id or message_id is None:
        return {"status": "ignored", "reason": "missing_chat_or_message_id", "update_id": update_id}

    source = db.fetch_one(
        "SELECT * FROM telegram_sources WHERE chat_id=? AND is_active IN (1, TRUE) "
        "ORDER BY source_id ASC",
        (chat_id,),
    )
    if not source:
        # Bot API cannot read groups it hasn't joined — ignore silently (200 to Telegram).
        return {"status": "ignored", "reason": "unregistered_source", "update_id": update_id}

    content_type = detect_content_type(msg)
    reference = build_message_reference(chat, message_id)

    try:
        event_id = db.execute(
            "INSERT INTO telegram_events "
            "(source_id, case_id, update_id, message_id, content_type, message_reference, review_status) "
            "VALUES (?, NULL, ?, ?, ?, ?, 'new')",
            (source["source_id"], update_id, message_id, content_type, reference),
        )
    except Exception as exc:  # UNIQUE(update_id) race -> duplicate delivery
        if "UNIQUE" in str(exc) or "Duplicate" in str(exc):
            return {"status": "duplicate", "update_id": update_id}
        raise

    owner = db.fetch_one("SELECT * FROM users WHERE user_id=?", (source["user_id"],))
    if owner:
        notify_user(
            owner,
            {"event_id": event_id},
            "Potential privacy incident detected\n\n"
            "A message reference from one of your registered Telegram sources "
            "has been recorded and requires human review.\n\n"
            f"Source: {source.get('chat_title') or 'Registered public source'}\n"
            f"Content: {content_type.title()}\n"
            f"Reference: {reference}\n"
            "Status: Requires review",
        )
    return {"status": "created", "event_id": event_id, "update_id": update_id,
            "content_type": content_type, "message_reference": reference}
