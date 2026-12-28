import os

from flask import jsonify, render_template, session

from config import Config
from routes.analysis import analysis_bp
from routes.auth import get_current_user
from routes.cases import cases_bp
from routes.removal import removal_bp
from routes.telegram import telegram_bp
from services import db


def create_app(test_config=None):
    from flask import Flask

    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    with app.app_context():
        db.init_db()

    app.register_blueprint(telegram_bp)
    app.register_blueprint(cases_bp)
    app.register_blueprint(removal_bp)
    app.register_blueprint(analysis_bp)

    # auth blueprint is registered in routes/auth.py via its own name;
    # import here to avoid a cycle at module import time.
    from routes.auth import auth_bp

    app.register_blueprint(auth_bp)

    @app.route("/")
    def dashboard():
        user = get_current_user()
        if not user:
            return render_template("landing.html")
        uid = user["user_id"]
        stats = {
            "cases": db.fetch_one("SELECT COUNT(*) AS n FROM cases WHERE user_id=?", (uid,))["n"],
            "sources": db.fetch_one(
                "SELECT COUNT(*) AS n FROM telegram_sources WHERE user_id=? AND is_active IN (1, TRUE)", (uid,)
            )["n"],
            "new_events": db.fetch_one(
                "SELECT COUNT(*) AS n FROM telegram_events e JOIN telegram_sources s "
                "ON s.source_id=e.source_id WHERE s.user_id=? AND e.review_status='new'", (uid,)
            )["n"],
            "draft_reports": db.fetch_one(
                "SELECT COUNT(*) AS n FROM telegram_reports r JOIN cases c ON c.case_id=r.case_id "
                "WHERE c.user_id=? AND r.report_status='draft'", (uid,)
            )["n"],
        }
        notifications = db.fetch_all(
            "SELECT * FROM telegram_notifications WHERE user_id=? ORDER BY notification_id DESC LIMIT 5",
            (uid,),
        )
        bot_configured = bool(app.config.get("TELEGRAM_BOT_TOKEN"))
        return render_template(
            "dashboard.html", stats=stats, notifications=notifications, bot_configured=bot_configured
        )

    @app.route("/health")
    def health():
        return jsonify(
            status="ok",
            database=app.config.get("DB_ENGINE", "sqlite"),
            telegram_configured=bool(app.config.get("TELEGRAM_BOT_TOKEN")),
            session_user=session.get("user_id"),
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=port, debug=debug)
