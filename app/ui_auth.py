"""Sign in / create account screen, including the email verification code step."""
import smtplib

import psycopg2
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLineEdit, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

import accounts
from ui_common import ROLES, button, error_text, label
from ui_theme import DANGER, SUCCESS

SIGNIN, SIGNUP, VERIFY = 0, 1, 2


class EmailWorker(QThread):
    """Sends the verification email in the background so the window stays responsive."""

    done = pyqtSignal(bool, str)

    def __init__(self, email, name, code):
        super().__init__()
        self.email, self.name, self.code = email, name, code

    def run(self):
        try:
            accounts.send_verification_email(self.email, self.name, self.code)
            self.done.emit(True, "")
        except (smtplib.SMTPException, OSError, RuntimeError, ValueError) as exc:
            self.done.emit(False, str(exc))


class AuthWidget(QWidget):
    """Emits logged_in(user_id, full_name, role) when the user has signed in."""

    logged_in = pyqtSignal(int, str, str)

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.worker = None
        self.pending_email = None
        self.pending_name = None
        self.setObjectName("authPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        card = QFrame()
        card.setObjectName("card")
        card.setFixedWidth(430)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(36, 32, 36, 32)
        card_layout.setSpacing(8)

        title = label("ResearchHub", "cardTitle")
        subtitle = label("Research paper management system", "muted")
        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addSpacing(14)

        toggle = QHBoxLayout()
        toggle.setSpacing(8)
        self.btn_signin = QPushButton("Sign in")
        self.btn_signup = QPushButton("Create account")
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for index, btn in enumerate((self.btn_signin, self.btn_signup)):
            btn.setCheckable(True)
            btn.setProperty("kind", "toggle")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.group.addButton(btn, index)
            toggle.addWidget(btn)
        self.btn_signin.clicked.connect(lambda: self.show_page(SIGNIN))
        self.btn_signup.clicked.connect(lambda: self.show_page(SIGNUP))
        card_layout.addLayout(toggle)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_signin())
        self.pages.addWidget(self._build_signup())
        self.pages.addWidget(self._build_verify())
        card_layout.addWidget(self.pages)

        self.message = label("", "message")
        self.message.setWordWrap(True)
        card_layout.addWidget(self.message)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(card)
        row.addStretch(1)
        root = QVBoxLayout(self)
        root.addStretch(1)
        root.addLayout(row)
        root.addStretch(1)
        self.show_page(SIGNIN)

    # ------------------------------------------------------------------
    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        self.btn_signin.setChecked(index == SIGNIN)
        self.btn_signup.setChecked(index != SIGNIN)
        self.set_message("")

    def set_message(self, text, ok=False):
        self.message.setText(text)
        self.message.setStyleSheet(f"color: {SUCCESS if ok else DANGER};")

    def set_busy(self, busy):
        for btn in self.findChildren(QPushButton):
            btn.setEnabled(not busy)
        if busy:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()

    def reset(self):
        for field in (self.si_email, self.si_password, self.su_name, self.su_email,
                      self.su_password, self.su_confirm, self.vf_code):
            field.clear()
        self.su_role.setCurrentText(ROLES[0])
        self.show_page(SIGNIN)

    def _field(self, layout, text, password=False):
        layout.addWidget(label(text, "fieldLabel"))
        widget = QLineEdit()
        if password:
            widget.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(widget)
        return widget

    def _primary(self, layout, text, command):
        btn = button(text, command, primary=True)
        btn.setMinimumHeight(38)
        layout.addSpacing(10)
        layout.addWidget(btn)
        return btn

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    def _build_signin(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        self.si_email = self._field(lay, "Email")
        self.si_email.setPlaceholderText("you@example.com")
        self.si_password = self._field(lay, "Password", password=True)
        self.si_password.returnPressed.connect(self.do_signin)
        self._primary(lay, "Sign in", self.do_signin)
        lay.addStretch(1)
        return page

    def _build_signup(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self.su_name = self._field(lay, "Full name")
        self.su_email = self._field(lay, "Email")
        self.su_password = self._field(lay, f"Password (at least {accounts.MIN_PASSWORD_LENGTH} characters)",
                                       password=True)
        self.su_confirm = self._field(lay, "Confirm password", password=True)
        lay.addWidget(label("Role", "fieldLabel"))
        self.su_role = QComboBox()
        self.su_role.addItems(ROLES)
        lay.addWidget(self.su_role)
        self.su_confirm.returnPressed.connect(self.do_signup)
        self._primary(lay, "Send verification code", self.do_signup)
        lay.addStretch(1)
        return page

    def _build_verify(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        self.vf_info = label("", "muted")
        self.vf_info.setWordWrap(True)
        lay.addWidget(self.vf_info)
        self.vf_code = QLineEdit()
        self.vf_code.setMaxLength(6)
        self.vf_code.setPlaceholderText("000000")
        self.vf_code.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.vf_code.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.vf_code.setMinimumHeight(56)
        self.vf_code.returnPressed.connect(self.do_verify)
        lay.addSpacing(8)
        lay.addWidget(self.vf_code)
        self._primary(lay, "Verify and create account", self.do_verify)
        row = QHBoxLayout()
        row.addWidget(button("Send new code", self.do_resend))
        row.addWidget(button("Back", lambda: self.show_page(SIGNUP)))
        lay.addLayout(row)
        lay.addStretch(1)
        return page

    # ------------------------------------------------------------------
    # Sign in
    # ------------------------------------------------------------------
    def do_signin(self):
        email = self.si_email.text().strip().lower()
        password = self.si_password.text()
        if not email or not password:
            return self.set_message("Enter your email and password.")
        try:
            found = self.db.find_verified_user(email)
        except psycopg2.Error as exc:
            return self.set_message(error_text(exc))
        if found is None or not accounts.check_hash(password, found[1]):
            return self.set_message("Email or password is incorrect, or the account is not verified yet.")
        self.si_password.clear()
        self.logged_in.emit(found[0], found[2], found[3])

    # ------------------------------------------------------------------
    # Create account
    # ------------------------------------------------------------------
    def do_signup(self):
        name = self.su_name.text().strip()
        email = self.su_email.text().strip().lower()
        password = self.su_password.text()
        if not name:
            return self.set_message("Please enter your full name.")
        if not accounts.valid_email(email):
            return self.set_message("Please enter a valid email address.")
        if len(password) < accounts.MIN_PASSWORD_LENGTH:
            return self.set_message(f"The password must be at least {accounts.MIN_PASSWORD_LENGTH} characters.")
        if password != self.su_confirm.text():
            return self.set_message("The two passwords do not match.")
        try:
            status = self.db.account_status(email)
        except psycopg2.Error as exc:
            return self.set_message(error_text(exc))
        if status == "verified":
            return self.set_message("An account with this email already exists. Sign in instead.")

        code = accounts.new_code()
        try:
            self.db.save_pending(email, name, self.su_role.currentText(), accounts.make_hash(password),
                                 accounts.make_hash(code), accounts.CODE_TTL_MINUTES)
        except psycopg2.Error as exc:
            return self.set_message(error_text(exc))
        self.pending_email, self.pending_name = email, name
        self._send_code(email, name, code, self._signup_sent)

    def _signup_sent(self, ok, err):
        if not ok:
            try:
                self.db.delete_pending(self.pending_email)
            except psycopg2.Error:
                pass
            return self.set_message(f"The verification email could not be sent. {err}")
        self.vf_info.setText(f"Enter the 6-digit code sent to {self.pending_email}. "
                             f"It expires in {accounts.CODE_TTL_MINUTES} minutes.")
        self.vf_code.clear()
        self.show_page(VERIFY)
        self.set_message(f"We sent a 6-digit code to {self.pending_email}.", ok=True)
        self.vf_code.setFocus()

    # ------------------------------------------------------------------
    # Email code
    # ------------------------------------------------------------------
    def _send_code(self, email, name, code, on_done):
        """Send the email in a background thread, then call on_done(ok, error_text)."""
        self.set_busy(True)
        self.set_message("Sending the verification email...", ok=True)
        self._on_sent = on_done
        self.worker = EmailWorker(email, name, code)
        self.worker.done.connect(self._finish_send)
        self.worker.start()

    def _finish_send(self, ok, err):
        self.set_busy(False)
        self._on_sent(ok, err)

    def do_verify(self):
        code = self.vf_code.text().strip()
        if not code:
            return self.set_message("Enter the code from your email.")
        email = self.pending_email
        try:
            pending = self.db.get_pending(email)
            if pending is None or not pending[2]:
                return self.set_message("This code has expired. Please create the account again.")
            code_hash, attempts, _ = pending
            if attempts >= accounts.MAX_CODE_ATTEMPTS:
                self.db.delete_pending(email)
                return self.set_message("Too many wrong codes. Please create the account again.")

            if accounts.check_hash(code, code_hash):
                uid = self.db.finish_signup(email)
                if uid is None:
                    return self.set_message("Something went wrong. Please create the account again.")
                _, full_name, role = self.db.user_by_id(uid)
                self.logged_in.emit(uid, full_name, role)
                return

            self.db.bump_attempts(email)
        except psycopg2.Error as exc:
            return self.set_message(error_text(exc))
        left = accounts.MAX_CODE_ATTEMPTS - attempts - 1
        self.set_message(f"That code is not correct. {left} attempt(s) left.")

    def do_resend(self):
        email, name = self.pending_email, self.pending_name
        try:
            if self.db.get_pending(email) is None:
                return self.set_message("Please create the account again.")
            code = accounts.new_code()
            self.db.refresh_pending(email, accounts.make_hash(code), accounts.CODE_TTL_MINUTES)
        except psycopg2.Error as exc:
            return self.set_message(error_text(exc))
        self._send_code(email, name, code, self._resend_sent)

    def _resend_sent(self, ok, err):
        if ok:
            self.set_message("A new code has been sent.", ok=True)
            self.vf_code.clear()
        else:
            self.set_message(f"The email could not be sent. {err}")
