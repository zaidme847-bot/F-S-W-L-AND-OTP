"""Sign up and log in with an email address or phone number, plus a password."""
import re
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

import otp
from database import connect
from excel import export_users

HERE = Path(__file__).resolve().parent
KEY_FILE = HERE / "secret.key"
MAX_TRIES, LOCK_SECONDS = 5, 300
failed = {}  # login id -> times of recent wrong passwords

auth = Blueprint("auth", __name__, url_prefix="/api")


def secret_key():
    # Made once and kept, so people stay logged in after a restart
    if not KEY_FILE.exists():
        KEY_FILE.write_text(secrets.token_hex(32))
    return KEY_FILE.read_text().strip()


def clean_login(value):
    """Return a tidy email or phone number, or None if it is not valid."""
    value = value.strip()
    if "@" in value:
        return value.lower() if re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", value) else None
    number = re.sub(r"[\s()-]", "", value)
    if re.fullmatch(r"[6-9]\d{9}", number):  # 10-digit Indian mobile number
        return "+91" + number
    return number if re.fullmatch(r"\+[1-9]\d{7,14}", number) else None


def error(message, code=400):
    return jsonify(error=message), code


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def start_session(user_id, name):
    with closing(connect()) as db, db:
        db.execute("UPDATE users SET last_login = ?, login_count = login_count + 1 WHERE id = ?",
                   (now(), user_id))
    export_users()
    session.clear()
    session["user_id"] = user_id
    session["name"] = name
    return jsonify(name=name)


@auth.post("/signup")
def signup():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()[:60]
    login = clean_login(str(data.get("login", "")))
    password = str(data.get("password", ""))
    if not name:
        return error("Please enter your name.")
    if not login:
        return error("Enter a valid email address or phone number.")
    if not 8 <= len(password) <= 128:
        return error("Use a password of 8 to 128 characters.")
    try:
        with closing(connect()) as db, db:
            # The password itself is never saved, only its hash
            user_id = db.execute(
                "INSERT INTO users (login, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (login, name, generate_password_hash(password), now())).lastrowid
    except sqlite3.IntegrityError:
        return error("An account already exists for this. Please log in.", 409)
    return start_session(user_id, name)


@auth.post("/login")
def log_in():
    data = request.get_json(silent=True) or {}
    login = clean_login(str(data.get("login", "")))
    password = str(data.get("password", ""))[:128]
    if not login:
        return error("Enter a valid email address or phone number.")

    recent = [t for t in failed.get(login, []) if time.time() - t < LOCK_SECONDS]
    if len(recent) >= MAX_TRIES:
        return error("Too many wrong attempts. Try again in 5 minutes.", 429)

    with closing(connect()) as db:
        user = db.execute("SELECT id, name, password_hash FROM users WHERE login = ?",
                          (login,)).fetchone()
    if not user or not check_password_hash(user[2], password):
        failed[login] = recent + [time.time()]
        return error("Invalid email or password.", 401)
    failed.pop(login, None)
    return start_session(user[0], user[1])


@auth.post("/forgot")
def forgot():
    """Send a one-time code to the account's email address or phone."""
    data = request.get_json(silent=True) or {}
    login = clean_login(str(data.get("login", "")))
    if not login:
        return error("Enter a valid email address or phone number.")
    with closing(connect()) as db:
        exists = db.execute("SELECT 1 FROM users WHERE login = ?", (login,)).fetchone()
    wait = otp.request_code(login, bool(exists))
    if wait:
        return error(wait, 429)
    # The same answer either way, so nobody can find out who has an account
    message = "If an account exists, an OTP has been sent. It is valid for 10 minutes."
    if not otp.is_configured(login):
        message += " (Demo mode: sending is not set up, so look for the OTP in the server window.)"
    return jsonify(message=message)


@auth.post("/reset")
def reset():
    """Set a new password using the one-time code."""
    data = request.get_json(silent=True) or {}
    login = clean_login(str(data.get("login", "")))
    code = str(data.get("otp", "")).strip()
    password = str(data.get("password", ""))
    if not login:
        return error("Enter a valid email address or phone number.")
    if not 8 <= len(password) <= 128:
        return error("Use a password of 8 to 128 characters.")
    if not otp.use_code(login, code):
        return error("Wrong or expired OTP.", 401)
    with closing(connect()) as db, db:
        db.execute("UPDATE users SET password_hash = ? WHERE login = ?",
                   (generate_password_hash(password), login))
    failed.pop(login, None)
    export_users()
    return jsonify(message="Password changed. Please log in with your new password.")


@auth.post("/logout")
def log_out():
    session.clear()
    return jsonify(ok=True)
