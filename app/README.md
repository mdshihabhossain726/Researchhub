# ResearchHub Desktop App

A PyQt6 desktop interface for the ResearchHub PostgreSQL database. The app stores
nothing itself: every action runs SQL, so the tables, views, functions, procedure and
triggers are doing the work.

For full project documentation see the [main README](../README.md).

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# edit .env and set PGPASSWORD
python researchhub_app.py
```

- Run `01_schema.sql` to `04_functions_triggers.sql`, then `06_accounts.sql`, in the
  `researchhub` database (see the main README). `02_sample_data.sql` is optional.
- Uses PyQt6 (installed by `requirements.txt`). Python 3.9 or later.
- Without a `.env` password the app asks for connection details in a window.
- **Accounts:** *Sign up* asks for name, email, password and role, then emails a 6-digit code
  (valid 15 minutes, 5 tries). *Sign in* uses email and password. Set the `SMTP_*` values in `.env` first.
  Old users created before this version (for example the sample users) can claim their account by
  signing up with the same email; their data is kept.
- `.env` is git-ignored, so your password never reaches GitHub. Only `.env.example` is shared.

## Files

| File | Purpose |
|---|---|
| `researchhub_app.py` | Startup and main window |
| `ui_auth.py` | Sign in, sign up and email code screen |
| `ui_tabs.py` | All main tabs |
| `ui_common.py` | Tables, forms, buttons and messages |
| `ui_theme.py` | Colours and the style sheet |
| `db.py` | Database access layer (psycopg2) |
| `requirements.txt` | Python dependencies |
| `accounts.py` | Password hashing, verification codes, sending the email |
| `.env.example` | Settings template (fake values) |

## Windows executable (optional)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed researchhub_app.py
```

The `.exe` appears in `dist/`.
