"""AI-analysis demo endpoints for independently sourced, consented data.

Kept deliberately separate from the Telegram ingestion module: Telegram
content is never sent here.
"""
from flask import Blueprint, render_template, request

from models.text_detector import analyze_text
from routes.auth import login_required

analysis_bp = Blueprint("analysis", __name__)


@analysis_bp.route("/analysis/text", methods=["GET", "POST"])
@login_required
def analysis_text():
    result = None
    if request.method == "POST":
        result = analyze_text(request.form.get("text", ""))
    return render_template("analysis.html", result=result)
