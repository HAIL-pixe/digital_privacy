import functools

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from services import db

auth_bp = Blueprint("auth", __name__)


def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return db.fetch_one("SELECT * FROM users WHERE user_id=?", (uid,))


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        telegram_chat_id = request.form.get("telegram_chat_id", "").strip() or None
        if not full_name or not email or len(password) < 8:
            flash("Name, email and a password of at least 8 characters are required.")
        elif db.fetch_one("SELECT user_id FROM users WHERE email=?", (email,)):
            flash("An account with that email already exists.")
        else:
            db.execute(
                "INSERT INTO users (full_name, email, password_hash, telegram_chat_id) VALUES (?, ?, ?, ?)",
                (full_name, email, generate_password_hash(password), telegram_chat_id),
            )
            flash("Account created. Please log in.")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = db.fetch_one("SELECT * FROM users WHERE email=?", (email,))
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["user_id"]
            session["user_email"] = user["email"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
