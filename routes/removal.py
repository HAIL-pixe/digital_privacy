from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from routes.auth import get_current_user, login_required
from services import db
from services.report_generator import generate_removal_report

removal_bp = Blueprint("removal", __name__)

REPORT_STATUSES = ("draft", "ready", "submitted", "under_review", "removed", "rejected")


def _owned_report(report_id, user_id):
    return db.fetch_one(
        "SELECT r.* FROM telegram_reports r JOIN cases c ON c.case_id=r.case_id "
        "WHERE r.telegram_report_id=? AND c.user_id=?",
        (report_id, user_id),
    )


@removal_bp.route("/removal_requests")
@login_required
def removal_list():
    user = get_current_user()
    reports = db.fetch_all(
        "SELECT r.*, c.title AS case_title, e.message_reference, e.content_type "
        "FROM telegram_reports r "
        "JOIN cases c ON c.case_id=r.case_id "
        "JOIN telegram_events e ON e.event_id=r.event_id "
        "WHERE c.user_id=? ORDER BY r.telegram_report_id DESC",
        (user["user_id"],),
    )
    return render_template("removal_requests.html", reports=reports, statuses=REPORT_STATUSES)


@removal_bp.route("/removal_requests/from_event/<int:event_id>", methods=["POST"])
@login_required
def create_report_from_event(event_id):
    """Create a DRAFT report. The user reviews/downloads it and submits it
    themselves via Telegram's own reporting mechanism."""
    user = get_current_user()
    event = db.fetch_one("SELECT * FROM telegram_events WHERE event_id=?", (event_id,))
    source = db.fetch_one(
        "SELECT * FROM telegram_sources WHERE source_id=? AND user_id=?",
        (event["source_id"], user["user_id"]) if event else (0, user["user_id"]),
    )
    if not event or not source:
        abort(404)

    case_id = request.form.get("case_id", "").strip()
    if case_id:
        case = db.fetch_one(
            "SELECT * FROM cases WHERE case_id=? AND user_id=?", (case_id, user["user_id"])
        )
        if not case:
            abort(404)
    elif event.get("case_id"):
        case = db.fetch_one("SELECT * FROM cases WHERE case_id=?", (event["case_id"],))
    else:
        case = None
    if not case:
        flash("Link a case first: create/select a case (Submit a Case), then generate the report.")
        return redirect(url_for("telegram.telegram_events"))

    report_text = generate_removal_report(case, event, source)
    db.execute(
        "INSERT INTO telegram_reports (case_id, event_id, report_status, report_text) "
        "VALUES (?, ?, 'draft', ?)",
        (case["case_id"], event_id, report_text),
    )
    # Link the event to the case for traceability.
    db.execute("UPDATE telegram_events SET case_id=? WHERE event_id=?", (case["case_id"], event_id))
    flash("Draft removal report generated. Download, review it, and submit it yourself.")
    return redirect(url_for("removal.removal_list"))


@removal_bp.route("/removal_requests/<int:report_id>/status", methods=["POST"])
@login_required
def update_report_status(report_id):
    user = get_current_user()
    report = _owned_report(report_id, user["user_id"])
    if not report:
        abort(404)
    new_status = request.form.get("report_status", "").strip()
    if new_status not in REPORT_STATUSES:
        flash("Invalid report status.")
        return redirect(url_for("removal.removal_list"))
    if new_status == "submitted":
        db.execute(
            "UPDATE telegram_reports SET report_status=?, submitted_at=CURRENT_TIMESTAMP, "
            "platform_reference=? WHERE telegram_report_id=?",
            (new_status, request.form.get("platform_reference", "").strip() or None, report_id),
        )
    else:
        db.execute(
            "UPDATE telegram_reports SET report_status=? WHERE telegram_report_id=?",
            (new_status, report_id),
        )
    return redirect(url_for("removal.removal_list"))


@removal_bp.route("/removal_requests/<int:report_id>/download")
@login_required
def download_report(report_id):
    user = get_current_user()
    report = _owned_report(report_id, user["user_id"])
    if not report:
        abort(404)
    text = report.get("report_text") or "(No report text stored)"
    return Response(
        text,
        mimetype="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="telegram-report-{report_id}.txt"'},
    )
