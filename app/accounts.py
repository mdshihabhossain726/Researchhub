"""
Account helpers: password hashing, verification codes and the verification email.
Standard library only.

Email settings are read from app/.env:
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
"""
import hashlib
import hmac
import os
import re
import secrets
import smtplib
import ssl
from email.message import EmailMessage

PBKDF2_ITERATIONS = 200_000
CODE_TTL_MINUTES = 15
MAX_CODE_ATTEMPTS = 5
MIN_PASSWORD_LENGTH = 8

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def valid_email(email):
    return len(email) <= 150 and bool(_EMAIL_RE.match(email))


def make_hash(secret):
    """Hash a password or code. Stored as 'salt$digest'."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode(), bytes.fromhex(salt), PBKDF2_ITERATIONS)
    return f"{salt}${digest.hex()}"


def check_hash(secret, stored):
    try:
        salt, expected = stored.split("$")
    except (ValueError, AttributeError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode(), bytes.fromhex(salt), PBKDF2_ITERATIONS)
    return hmac.compare_digest(digest.hex(), expected)


def new_code():
    return f"{secrets.randbelow(1_000_000):06d}"


def send_verification_email(to_address, name, code):
    """Send the 6-digit code. Raises RuntimeError if email is not configured."""
    host = os.environ.get("SMTP_HOST", "").strip()
    if not host:
        raise RuntimeError("Email is not configured. Set SMTP_HOST and the other SMTP_ "
                           "values in app/.env, then try again.")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASSWORD", "")

    msg = EmailMessage()
    msg["Subject"] = "Your ResearchHub verification code"
    msg["From"] = os.environ.get("SMTP_FROM", user)
    msg["To"] = to_address
    msg.set_content(
        f"Hi {name},\n\n"
        f"Your ResearchHub verification code is: {code}\n\n"
        f"It expires in {CODE_TTL_MINUTES} minutes. If you did not sign up, you can ignore this email.\n")

    context = ssl.create_default_context()
    if port == 465:  # implicit TLS
        server = smtplib.SMTP_SSL(host, port, context=context, timeout=15)
    else:            # STARTTLS (587)
        server = smtplib.SMTP(host, port, timeout=15)
    with server:
        if port != 465:
            server.starttls(context=context)
        if user:
            server.login(user, password)
        server.send_message(msg)
