"""One-time codes for "forgot password", sent by email (Gmail) or SMS (Fast2SMS)."""
import configparser
import hashlib
import hmac
import json
import secrets
import smtplib
import threading
import time
import urllib.request
from email.message import EmailMessage
from pathlib import Path

SETTINGS = Path(__file__).resolve().parent / "otp_settings.ini"
LIFETIME, MAX_TRIES = 600, 5
RESEND_AFTER, MAX_PER_HOUR = 60, 5
codes = {}   # login -> [hash of code, expiry time, wrong tries]
sent = {}    # login -> times a code was asked for
lock = threading.Lock()


def setting(section, key):
    config = configparser.ConfigParser(interpolation=None)
    config.read(SETTINGS, encoding="utf-8")
    return config.get(section, key, fallback="").strip()


def is_configured(login):
    if "@" in login:
        return bool(setting("email", "address") and setting("email", "app_password"))
    return bool(setting("sms", "fast2sms_api_key"))


def digest(code):
    return hashlib.sha256(code.encode()).hexdigest()


def request_code(login, account_exists):
    """Make and send a code. Returns a message if the person must wait."""
    with lock:
        now = time.time()
        recent = [t for t in sent.get(login, []) if now - t < 3600]
        if recent and now - recent[-1] < RESEND_AFTER:
            return "Please wait a minute before asking for another OTP."
        if len(recent) >= MAX_PER_HOUR:
            return "Too many OTP requests. Try again in an hour."
        sent[login] = recent + [now]
        if not account_exists:
            return None
        code = f"{secrets.randbelow(1_000_000):06d}"
        codes[login] = [digest(code), now + LIFETIME, 0]
    # Sent in the background so the page answers equally fast for every login
    threading.Thread(target=send, args=(login, code), daemon=True).start()
    return None


def use_code(login, code):
    """True if the code is right. A code works only once."""
    with lock:
        entry = codes.get(login)
        if not entry:
            return False
        if time.time() > entry[1] or entry[2] >= MAX_TRIES:
            del codes[login]
            return False
        if not hmac.compare_digest(entry[0], digest(code)):
            entry[2] += 1
            return False
        del codes[login]
        return True


def send(login, code):
    text = f"Your AI Resume Analyzer OTP is {code}. It is valid for 10 minutes."
    if not is_configured(login):
        print(f"\n*** DEMO MODE *** OTP for {login}: {code}\n", flush=True)
        return
    try:
        send_email(login, text) if "@" in login else send_sms(login, text)
    except Exception as problem:
        print(f"Could not send the OTP to {login}: {problem}", flush=True)


def send_email(address, text):
    message = EmailMessage()
    message["Subject"] = "Your password reset OTP"
    message["From"] = setting("email", "address")
    message["To"] = address
    message.set_content(text + "\nIf you did not ask for this, ignore this email.")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(setting("email", "address"), setting("email", "app_password").replace(" ", ""))
        server.send_message(message)


def send_sms(number, text):
    if not number.startswith("+91"):
        raise ValueError("SMS works only for Indian (+91) numbers")
    body = json.dumps({"route": "q", "message": text, "numbers": number[3:]}).encode()
    request = urllib.request.Request(
        "https://www.fast2sms.com/dev/bulkV2", data=body,
        headers={"Authorization": setting("sms", "fast2sms_api_key"),
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        reply = json.load(response)
    if not reply.get("return"):
        raise RuntimeError(reply.get("message"))
