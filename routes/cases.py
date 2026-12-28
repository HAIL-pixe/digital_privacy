from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from routes.auth import get_current_user, login_required
from services import db

cases_bp = Blueprint("cases", __name__)


@cases_bp.route("/cases")
@login_required
def case_list():
    user = get_current_user()
    cases = db.fetch_all(
        "SELECT * FROM cases WHERE user_id=? ORDER BY case_id DESC", (user["user_id"],)
    )
    return render_template("cases.html", cases=cases)


@cases_bp.route("/submit_case", methods=["GET", "POST"])
@login_required
def submit_case():
    user = get_current_user()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("A title is required.")
        else:
            db.execute(
                "INSERT INTO cases (user_id, title, category, description, platform, "
                "content_type, message_reference, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'open')",
                (
                    user["user_id"],
                    title,
                    request.form.get("category", "").strip(),
                    request.form.get("description", "").strip(),
                    request.form.get("platform", "Telegram").strip(),
                    request.form.get("content_type", "").strip(),
                    request.form.get("message_reference", "").strip(),
                ),
            )
            flash("Case created.")
            return redirect(url_for("cases.case_list"))
    return render_template("submit_case.html")


@cases_bp.route("/cases/<int:case_id>")
@login_required
def case_detail(case_id):
    user = get_current_user()
    case = db.fetch_one(
        "SELECT * FROM cases WHERE case_id=? AND user_id=?", (case_id, user["user_id"])
    )
    if not case:
        abort(404)
    events = db.fetch_all(
        "SELECT * FROM telegram_events WHERE case_id=? ORDER BY event_id DESC", (case_id,)
    )
    return render_template("case_detail.html", case=case, events=events)
