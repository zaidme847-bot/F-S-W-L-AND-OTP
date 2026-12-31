"""Copies the registered users into an Excel sheet (backend/users.xlsx)."""
import os
import threading
from contextlib import closing
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from database import connect

SHEET = Path(__file__).resolve().parent / "users.xlsx"
COLUMNS = (("ID", 8), ("Name", 26), ("Email", 34), ("Phone", 18),
           ("Registered on", 22), ("Last login", 22), ("Total logins", 14))
lock = threading.Lock()


def export_users():
    """Rewrite the sheet. A problem here must never stop someone logging in."""
    try:
        with lock:
            write_sheet()
    except OSError:
        print("users.xlsx could not be updated. Close it in Excel; it updates next time.")


def write_sheet():
    with closing(connect()) as db:
        # Password hashes are deliberately not read
        users = db.execute("""SELECT id, name, login, created_at, last_login, login_count
                              FROM users ORDER BY id""").fetchall()
    book = Workbook()
    sheet = book.active
    sheet.title = "Users"
    sheet.append([title for title, _ in COLUMNS])
    for user_id, name, login, created, last, count in users:
        email, phone = (login, "") if "@" in login else ("", login)
        sheet.append([user_id, name, email, phone, created or "", last or "", count])
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # typed text is never run as an Excel formula
    for number, (_, width) in enumerate(COLUMNS):
        cell = sheet.cell(1, number + 1)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2B44D4")
        sheet.column_dimensions[cell.column_letter].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    temporary = SHEET.with_suffix(".tmp")
    book.save(temporary)
    os.replace(temporary, SHEET)


if __name__ == "__main__":
    export_users()
    print("Saved", SHEET)
