<div align="center">

<img src="assets/banner.svg" alt="ResearchHub: Research Paper Management System" width="100%">

<br>

**A relational database project for storing, searching and managing academic research papers, with a clean desktop interface.**

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-PL%2FpgSQL-1B3F8F?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)

**Database Systems Lab (CSE 208) · Bangladesh University of Business & Technology (BUBT)**

[Features](#-features) · [Screenshots](#-screenshots) · [Quick start](#-quick-start) · [Database design](#-database-design) · [Author](#-author)

</div>

---

## 📖 About

ResearchHub keeps research papers, authors, topics, personal reading libraries, literature reviews, citations and notes in one structured place. The focus is **relational database design and SQL**. The desktop app is a small front end that shows the database at work: every button runs SQL.

## ✨ Features

| | Feature | What it does |
|---|---|---|
| 👤 | **Accounts** | Sign up with an emailed 6-digit code, sign in with a password |
| 📄 | **Papers** | Add, edit, delete, search by title or author, filter by topic, view details |
| ✍️ | **Authors** | Authors linked to each paper in order; matched by name |
| 🏷️ | **Topics** | Classify papers under one or more topics |
| 📚 | **My Library** | Save papers and track progress: to read, reading, completed |
| 🔗 | **Citations** | Record who cites whom. A paper cannot cite a later-published one |
| 📝 | **Reviews & Notes** | A 1 to 5 rating and review per paper, plus private notes |
| 📊 | **Reports** | Nine ready-made reports using GROUP BY, HAVING, joins and subqueries |

## 🖼️ Screenshots

<div align="center">

<img src="docs/screenshots/login.PNG" alt="Log In tab" width="49%">
<img src="docs/screenshots/papers.PNG" alt="Papers tab" width="49%">
<img src="docs/screenshots/library.PNG" alt="My Library tab" width="49%">

<img src="docs/screenshots/citations.PNG" alt="Citations tab" width="49%">
<img src="docs/screenshots/reports.PNG" alt="Reports tab" width="49%">

</div>

## 🛠️ Tech stack

| Tool | Role |
|---|---|
| **PostgreSQL** | Relational database |
| **pgAdmin 4** | Administration, SQL execution, ER diagram |
| **SQL & PL/pgSQL** | Tables, views, indexes, functions, a procedure and triggers |
| **Python, PyQt6, psycopg2** | Desktop interface connected to the database |

## 🗄️ Database design

The database has **10 tables** in third normal form (3NF). Many-to-many relationships use junction tables.

| Table | Purpose |
|---|---|
| `users` | Registered users |
| `papers` | Paper details |
| `authors` | Author information |
| `paper_authors` | Papers ↔ authors, with author order |
| `topics` | Research topics |
| `paper_topics` | Papers ↔ topics |
| `library_papers` | Papers saved by each user, with reading status |
| `literature_reviews` | A user's review and rating of a paper |
| `citations` | Which paper cites which (self-referencing) |
| `paper_notes` | A user's private notes on a paper |

```mermaid
erDiagram
    users ||--o{ library_papers : saves
    papers ||--o{ library_papers : "saved in"
    users ||--o{ literature_reviews : writes
    papers ||--o{ literature_reviews : "reviewed in"
    users ||--o{ paper_notes : writes
    papers ||--o{ paper_notes : "noted in"
    papers ||--o{ paper_authors : has
    authors ||--o{ paper_authors : writes
    papers ||--o{ paper_topics : "classified by"
    topics ||--o{ paper_topics : contains
    papers ||--o{ citations : "cites"
    papers ||--o{ citations : "cited by"
```

**Database objects:** 4 views, 8 indexes, 3 functions, 1 stored procedure and 2 triggers.

**Triggers:**
- `trg_paper_notes_updated_at` refreshes `updated_at` whenever a note is edited.
- `trg_citations_validate` rejects a citation to a paper published in a later year.

## 🚀 Quick start

### 1. Set up the database

1. Install PostgreSQL and pgAdmin 4.
2. Create a database named `researchhub`.
3. Open the Query Tool on it and run these files **in order**:

   | Order | File | Required |
   |---|---|---|
   | 1 | `01_schema.sql` | ✅ |
   | 2 | `02_sample_data.sql` | optional, recommended |
   | 3 | `03_views_indexes.sql` | ✅ |
   | 4 | `04_functions_triggers.sql` | ✅ |
   | 5 | `06_accounts.sql` | ✅ for sign up / sign in |

   `05_queries_and_tests.sql` holds demo queries. Run them one at a time.
   (Order 5 is `06_accounts.sql`, which adds password sign-in and email verification.)

### 2. Run the desktop app

Requires Python 3.9 or later.

```bash
git clone https://github.com/mdshihabhossain726/Researchhub.git
cd Researchhub/app
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
```

Open `.env` and set `PGPASSWORD`. Then start the app:

```bash
python researchhub_app.py
```

> 🔒 `.env` is git-ignored, so your passwords never reach GitHub. Only `.env.example` (with fake values) is shared. Without a `.env` password the app asks for connection details in a window.

**Email setup (for Sign up):** fill the `SMTP_*` lines in `.env`. A Gmail App Password works well. Without them, Sign up shows a clear message and Sign in still works for verified accounts.

## 🧠 SQL concepts demonstrated

| Concept | Where |
|---|---|
| Tables, primary and foreign keys, UNIQUE, CHECK | `01_schema.sql` |
| INSERT, UPDATE, DELETE | `02_sample_data.sql`, `05_queries_and_tests.sql` |
| SELECT with WHERE and ORDER BY | `05_queries_and_tests.sql` |
| INNER JOIN and LEFT JOIN | `05_queries_and_tests.sql` |
| GROUP BY, HAVING, aggregates | `05_queries_and_tests.sql` |
| Subqueries | `05_queries_and_tests.sql` |
| Views and indexes | `03_views_indexes.sql` |
| Functions, procedure and triggers (PL/pgSQL) | `04_functions_triggers.sql` |

## 📂 Project structure

```
Researchhub/
├── 01_schema.sql              # tables, keys and constraints
├── 02_sample_data.sql         # sample data
├── 03_views_indexes.sql       # views and indexes
├── 04_functions_triggers.sql  # functions, procedure, triggers
├── 05_queries_and_tests.sql   # demo queries and constraint tests
├── 06_accounts.sql            # password and email verification tables
├── assets/
│   └── banner.svg
├── docs/screenshots/          # app screenshots for this README
└── app/                       # desktop application
    ├── researchhub_app.py     # startup and main window
    ├── ui_auth.py, ui_tabs.py, ui_common.py, ui_theme.py  # PyQt6 interface
    ├── db.py                  # database access layer
    ├── requirements.txt
    ├── .env.example
    └── README.md
```

## ⚠️ Limitations

- A desktop interface, not a web application.
- Paper details only (title, abstract, year, authors, topics). PDF files are not stored.
- Citations are entered manually; there is no external API integration.
- No recommendation or machine-learning features.

## 📝 Notes

- The sample papers and authors are real, well-known publications used only as illustrative data. Affiliations and citation links are simplified.
- User names and emails in the sample data are dummy values.

## 👨‍💻 Author

**Md. Shihab Hossain**
GitHub: [@mdshihabhossain726](https://github.com/mdshihabhossain726)

**Team (3 members):** Md. Shihab Hossain, Srabone Jahan Joita, Md. Solaiman Badsha
B.Sc. in CSE, Bangladesh University of Business & Technology (BUBT)

---

<div align="center">

### 🤝 Connect with me

[![GitHub](https://img.shields.io/badge/GitHub-mdshihabhossain726-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/mdshihabhossain726)
[![Email](https://img.shields.io/badge/Email-mdshihabhossain726%40gmail.com-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:mdshihabhossain726@gmail.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Md%20Shihab%20Hossain-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/mdshihabhossain726/)
[![Website](https://img.shields.io/badge/Website-Visit%20Anytime-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white)](https://mdshihabhossain726.github.io/)

<sub>Made as a Database Systems Lab project 🎓</sub>

</div>
