"""Python backend: serves the front end and analyzes resumes (JSON API)."""
from io import BytesIO
from pathlib import Path

from docx import Document
from flask import Flask, jsonify, redirect, request, session
from pypdf import PdfReader

from analyzer import ROLES, analyze, compare_roles, match_job, match_role, writing_checks
from auth import auth, secret_key
from database import count_members
from excel import export_users

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
# Reject uploads larger than 5 MB
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
MAX_TEXT = 20000
# Keep skill groups in the order written in analyzer.py
app.json.sort_keys = False
app.secret_key = secret_key()
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.register_blueprint(auth)


@app.before_request
def require_login():
    """Only logged-in users can open the analyzer or use it."""
    if "user_id" in session:
        return None
    if request.path in ("/", "/index.html", "/builder", "/builder.html"):
        return redirect("/login")
    if request.path in ("/api/roles", "/api/analyze", "/api/members"):
        return jsonify(error="Please log in again."), 401
    return None


def error(message, code=400):
    return jsonify(error=message), code


def read_file(file):
    """Return the text of a PDF or Word file. Nothing is saved by this app."""
    data = BytesIO(file.read())
    if file.filename.lower().endswith(".pdf"):
        return "\n".join(page.extract_text() or "" for page in PdfReader(data).pages)
    document = Document(data)
    lines = [p.text for p in document.paragraphs]
    # Many resume templates put their content inside tables
    for table in document.tables:
        for row in table.rows:
            lines += [cell.text for cell in row.cells]
    return "\n".join(lines)


@app.route("/")
def home():
    return app.send_static_file("index.html")


@app.route("/login")
def login_page():
    return redirect("/") if "user_id" in session else app.send_static_file("login.html")


@app.route("/builder")
def builder_page():
    return app.send_static_file("builder.html")


@app.route("/api/roles")
def roles():
    return jsonify(roles=list(ROLES))


@app.route("/api/members")
def members():
    # Only the total is sent, never names, emails or phone numbers
    return jsonify(count=count_members())


@app.route("/api/analyze", methods=["POST"])
def analyze_resume():
    role = request.form.get("role")
    if role not in ROLES:
        return error("Please choose a job role.")

    if request.form.get("source") == "text":
        text = request.form.get("resume_text", "")[:MAX_TEXT]
        filename = "Pasted text"
        if not text.strip():
            return error("Please paste your resume text.")
    else:
        file = request.files.get("resume")
        if not file or not file.filename.lower().endswith((".pdf", ".docx")):
            return error("Please upload a PDF or Word (.docx) file.")
        filename = file.filename
        try:
            text = read_file(file)
        except Exception:
            return error("Could not read this file. It may be damaged or password protected.")
        if not text.strip():
            return error("No text found. This file may be a scanned image.")

    advert = request.form.get("advert", "").strip()[:MAX_TEXT]
    return jsonify(text=text, filename=filename, result=analyze(text),
                   match=match_role(role, text), roles_compared=compare_roles(text),
                   writing=writing_checks(text),
                   job=match_job(advert, text) if advert else None)


@app.errorhandler(413)
def too_large(_error):
    return error("That upload is larger than 5 MB.", 413)


# Write the Excel sheet when the server starts
export_users()


if __name__ == "__main__":
    app.run(debug=True)
