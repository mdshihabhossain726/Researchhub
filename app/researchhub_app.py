"""
ResearchHub - research paper management, desktop app (PyQt6).

Run:  python researchhub_app.py

The program stores nothing itself: every action runs SQL on PostgreSQL.
Connection settings and email settings are read from app/.env.
"""
import html
import os
import sys
import traceback

import psycopg2
from dotenv import load_dotenv
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QTabWidget, QVBoxLayout, QWidget,
)

from db import Database
from ui_auth import AuthWidget
from ui_common import (
    RATINGS, STATUSES, ask_form, button, error, error_text, info, label, parse_id, warn,
)
from ui_tabs import (
    AuthorsTopicsTab, CitationsTab, LibraryTab, PapersTab, ReportsTab, ReviewsNotesTab,
)
from ui_theme import STYLESHEET, apply_light_palette

load_dotenv()


class MainWindow(QMainWindow):
    TABS = [
        ("Papers", PapersTab), ("My Library", LibraryTab), ("Reviews & Notes", ReviewsNotesTab),
        ("Citations", CitationsTab), ("Authors & Topics", AuthorsTopicsTab), ("Reports", ReportsTab),
    ]

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.user_id = None
        self.user_name = ""
        self.user_role = ""
        self.setWindowTitle("ResearchHub - Research Paper Management System")
        self.resize(1180, 720)
        self.setMinimumSize(980, 620)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.auth = AuthWidget(db)
        self.auth.logged_in.connect(self.on_login)
        self.stack.addWidget(self.auth)
        self.main_page = self._build_main()
        self.stack.addWidget(self.main_page)
        self.stack.setCurrentWidget(self.auth)

    # ------------------------------------------------------------------
    def _build_main(self):
        page = QWidget()
        page.setObjectName("mainPage")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        root = QVBoxLayout(page)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(12)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(0)
        titles.addWidget(label("ResearchHub", "appTitle"))
        titles.addWidget(label("Research paper management system", "muted"))
        header.addLayout(titles)
        header.addStretch(1)

        self.user_label = QLabel()
        self.user_label.setObjectName("muted")
        self.user_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.avatar = QLabel()
        self.avatar.setObjectName("avatar")
        self.avatar.setFixedSize(44, 44)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(self.user_label)
        header.addSpacing(12)
        header.addWidget(self.avatar)
        header.addSpacing(12)
        header.addWidget(button("Sign out", self.sign_out))
        root.addLayout(header)

        self.tabs = QTabWidget()
        self.tab_objects = []
        for title, tab_class in self.TABS:
            tab = tab_class(self)
            self.tabs.addTab(tab, title.replace("&", "&&"))  # '&&' shows a literal &
            self.tab_objects.append(tab)
        root.addWidget(self.tabs, 1)
        return page

    # ------------------------------------------------------------------
    # Session
    # ------------------------------------------------------------------
    @property
    def current_user_id(self):
        return self.user_id

    def on_login(self, user_id, name, role):
        self.user_id, self.user_name, self.user_role = user_id, name, role
        initials = "".join(part[0] for part in name.split()[:2]).upper() or "?"
        self.avatar.setText(initials)
        self.user_label.setText(f"<b>{html.escape(name)}</b><br>"
                                f"<span style='color:#64748B'>{role.capitalize()}</span>")
        self.stack.setCurrentWidget(self.main_page)
        self.tabs.setCurrentIndex(0)
        self.refresh_all()

    def sign_out(self):
        self.user_id = None
        self.auth.reset()
        self.stack.setCurrentWidget(self.auth)

    def refresh_all(self):
        for tab in self.tab_objects:
            tab.refresh()

    # ------------------------------------------------------------------
    # Helpers used by the tabs
    # ------------------------------------------------------------------
    def change(self, func):
        """Run a write, then refresh every tab. Returns True on success."""
        try:
            func()
        except psycopg2.Error as exc:
            error(self, "Database error", error_text(exc))
            return False
        self.refresh_all()
        return True

    def pick(self, table, what):
        rid = table.selected_id()
        if rid is None:
            info(self, "Nothing selected", f"Please select a {what} in the table first.")
        return rid

    def paper_options(self):
        return [f"{pid} - {title}" for pid, title in
                self.db.rows("SELECT paper_id, title FROM papers ORDER BY title")]

    def add_to_library(self, paper_id, current_status="to_read"):
        values = ask_form(self, "Reading status", [("status", "Reading status", "combo", STATUSES)],
                          {"status": current_status})
        if values:
            self.change(lambda: self.db.query(
                "CALL sp_add_to_library(%s, %s, %s)", (self.current_user_id, paper_id, values["status"])))

    def review_dialog(self, paper_id=None):
        uid = self.current_user_id
        fields, initial = [], {}
        if paper_id is None:
            options = self.paper_options()
            if not options:
                return info(self, "No papers", "Add a paper first.")
            fields.append(("paper", "Paper", "combo", options))
        else:
            existing = self.db.rows(
                "SELECT summary, rating FROM literature_reviews WHERE user_id = %s AND paper_id = %s",
                (uid, paper_id))
            if existing:
                initial = {"summary": existing[0][0], "rating": existing[0][1]}
        fields += [("rating", "Rating (1-5)", "combo", RATINGS), ("summary", "Review", "text")]

        values = ask_form(self, "Literature Review", fields, initial)
        if not values:
            return
        if not values["summary"]:
            return warn(self, "Missing review", "Please write a short review.")
        target = paper_id if paper_id is not None else parse_id(values["paper"])
        self.change(lambda: self.db.query(
            """INSERT INTO literature_reviews (user_id, paper_id, summary, rating)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (user_id, paper_id)
               DO UPDATE SET summary = EXCLUDED.summary,
                             rating = EXCLUDED.rating,
                             review_date = CURRENT_DATE""",
            (uid, target, values["summary"], int(values["rating"]))))

    def note_dialog(self, paper_id=None, note_id=None, text=""):
        fields = []
        if paper_id is None and note_id is None:
            options = self.paper_options()
            if not options:
                return info(self, "No papers", "Add a paper first.")
            fields.append(("paper", "Paper", "combo", options))
        fields.append(("note", "Note", "text"))

        values = ask_form(self, "Edit Note" if note_id is not None else "New Note", fields, {"note": text})
        if not values:
            return
        if not values["note"]:
            return warn(self, "Empty note", "Please write something in the note.")
        if note_id is not None:
            self.change(lambda: self.db.query(
                "UPDATE paper_notes SET note_text = %s WHERE note_id = %s", (values["note"], note_id)))
        else:
            target = paper_id if paper_id is not None else parse_id(values["paper"])
            self.change(lambda: self.db.query(
                "INSERT INTO paper_notes (user_id, paper_id, note_text) VALUES (%s, %s, %s)",
                (self.current_user_id, target, values["note"])))


# ======================================================================
def connect(db):
    """Connect using app/.env if possible, otherwise ask. Returns True when connected."""
    fields = [("host", "Host", "entry"), ("port", "Port", "entry"), ("dbname", "Database", "entry"),
              ("user", "User", "entry"), ("password", "Password", "password")]
    initial = {
        "host": os.environ.get("PGHOST", "localhost"),
        "port": os.environ.get("PGPORT", "5432"),
        "dbname": os.environ.get("PGDATABASE", "researchhub"),
        "user": os.environ.get("PGUSER", "postgres"),
        "password": os.environ.get("PGPASSWORD", ""),
    }
    if initial["password"]:
        try:
            db.connect(**initial)
            return True
        except (psycopg2.Error, ValueError):
            pass

    while True:
        values = ask_form(None, "Connect to PostgreSQL", fields, initial)
        if values is None:
            return False
        try:
            db.connect(**values)
            return True
        except (psycopg2.Error, ValueError) as exc:
            initial = values
            error(None, "Connection failed",
                  f"{error_text(exc)}\n\nCheck that PostgreSQL is running, the details are correct, "
                  "and SQL scripts 01 to 04 and 06 have been run in this database.")


def show_unhandled(exc_type, exc, tb):
    traceback.print_exception(exc_type, exc, tb)
    if isinstance(exc, psycopg2.Error):
        error(None, "Database error", error_text(exc))
    else:
        error(None, "Unexpected error", str(exc))


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    apply_light_palette(app)
    app.setStyleSheet(STYLESHEET)
    sys.excepthook = show_unhandled

    db = Database()
    app.aboutToQuit.connect(db.close)
    if not connect(db):
        return 0

    window = MainWindow(db)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
