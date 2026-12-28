import hmac

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for

from routes.auth import get_current_user, login_required
from services import db
from services.telegram_ingestion import process_update

telegram_bp = Blueprint("telegram", __name__)

REVIEW_STATUSES = ("new", "under_review", "potential_harm", "not_harmful", "reported")
CHAT_TYPES = ("group", "supergroup", "channel")


@telegram_bp.route("/telegram/webhook", methods=["POST"])
def telegram_webhook():
    """Public endpoint called by Telegram. Secret-header verified.

    Returns 200 for ignored/duplicate updates so Telegram does not retry
    forever; returns 403 only for a bad/missing secret.
    """
    expected = current_app.config.get("TELEGRAM_WEBHOOK_SECRET", "")
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not expected or not hmac.compare_digest(supplied, expected):
        abort(403)
    update = request.get_json(silent=True)
    if not isinstance(update, dict):
        abort(400)
    result = process_update(update)
    return jsonify(result), 200


@telegram_bp.route("/telegram")
@login_required
def telegram_dashboard():
    user = get_current_user()
    sources = db.fetch_all(
        "SELECT * FROM telegram_sources WHERE user_id=? ORDER BY source_id DESC",
        (user["user_id"],),
    )
    bot_status = "Bot token not configured (set TELEGRAM_BOT_TOKEN in .env)"
    if current_app.config.get("TELEGRAM_BOT_TOKEN"):
        bot_status = "Token configured — use scripts/check_bot.py to verify with Telegram."
    return render_template("telegram.html", sources=sources, bot_status=bot_status)


@telegram_bp.route("/telegram/sources", methods=["POST"])
@login_required
def register_source():
    user = get_current_user()
    chat_id = request.form.get("chat_id", "").strip()
    chat_type = request.form.get("chat_type", "group").strip()
    username = request.form.get("username", "").strip().lstrip("@") or None
    if not chat_id:
        flash("Chat ID is required.")
    elif chat_type not in CHAT_TYPES:
        flash(f"Chat type must be one of: {', '.join(CHAT_TYPES)}.")
    else:
        try:
            db.execute(
                "INSERT INTO telegram_sources (user_id, chat_id, chat_title, chat_type, username, is_active) "
                "VALUES (?, ?, ?, ?, ?, 1)",
                (user["user_id"], chat_id, request.form.get("chat_title", "").strip(),
                 chat_type, username),
            )
            flash("Telegram source registered.")
        except Exception:
            flash("That source is already registered for your account.")
    return redirect(url_for("telegram.telegram_dashboard"))


@telegram_bp.route("/telegram/sources/<int:source_id>/toggle", methods=["POST"])
@login_required
def toggle_source(source_id):
    user = get_current_user()
    src = db.fetch_one(
        "SELECT * FROM telegram_sources WHERE source_id=? AND user_id=?",
        (source_id, user["user_id"]),
    )
    if not src:
        abort(404)
    db.execute(
        "UPDATE telegram_sources SET is_active=? WHERE source_id=?",
        (0 if src["is_active"] in (1, True) else 1, source_id),
    )
    return redirect(url_for("telegram.telegram_dashboard"))


@telegram_bp.route("/telegram/events")
@login_required
def telegram_events():
    user = get_current_user()
    status_filter = request.args.get("status", "").strip()
    sql = (
        "SELECT e.*, s.chat_title, s.chat_type, s.chat_id AS source_chat_id "
        "FROM telegram_events e JOIN telegram_sources s ON s.source_id = e.source_id "
        "WHERE s.user_id=?"
    )
    params = [user["user_id"]]
    if status_filter in REVIEW_STATUSES:
        sql += " AND e.review_status=?"
        params.append(status_filter)
    sql += " ORDER BY e.event_id DESC"
    events = db.fetch_all(sql, tuple(params))
    cases = db.fetch_all(
        "SELECT * FROM cases WHERE user_id=? ORDER BY case_id DESC", (user["user_id"],)
    )
    return render_template(
        "telegram_events.html", events=events, cases=cases,
        review_statuses=REVIEW_STATUSES, status_filter=status_filter,
    )


@telegram_bp.route("/telegram/events/<int:event_id>/review", methods=["POST"])
@login_required
def review_event(event_id):
    user = get_current_user()
    new_status = request.form.get("review_status", "").strip()
    if new_status not in REVIEW_STATUSES:
        flash("Invalid review status.")
        return redirect(url_for("telegram.telegram_events"))
    event = db.fetch_one(
        "SELECT e.* FROM telegram_events e JOIN telegram_sources s ON s.source_id=e.source_id "
        "WHERE e.event_id=? AND s.user_id=?",
        (event_id, user["user_id"]),
    )
    if not event:
        abort(404)
    db.execute(
        "UPDATE telegram_events SET review_status=? WHERE event_id=?",
        (new_status, event_id),
    )
    flash("Event review status updated. (Human review only — nothing is auto-reported.)")
    return redirect(url_for("telegram.telegram_events"))
