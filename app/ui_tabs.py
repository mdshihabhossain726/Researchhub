"""The main tabs. Each tab talks to the database through app.db and the helpers on the main window."""
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from ui_common import (
    DataTable, TOPICS_SQL, ask_form, button, button_row, confirm, info, label, parse_id,
    section_into, show_text, warn,
)


class Tab(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.db = app.db
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(20, 20, 20, 20)
        self.lay.setSpacing(12)

    def delete_row(self, table, what, sql, question, extra=()):
        """Ask first, then run sql with (*extra, selected_id)."""
        rid = self.app.pick(table, what)
        if rid is None:
            return
        name = table.selected_row()[1]
        if confirm(self, f"Delete {what}", question.format(name=name)):
            self.app.change(lambda: self.db.query(sql, (*extra, rid)))


# ======================================================================
class PapersTab(Tab):
    SEARCH_SQL = """
        SELECT d.paper_id, d.title, d.publication_year, d.venue, d.authors, d.topics
          FROM v_paper_details d
         WHERE (%(kw)s = '' OR d.title ILIKE %(pat)s OR COALESCE(d.authors, '') ILIKE %(pat)s)
           AND (%(topic)s IS NULL OR EXISTS (
                  SELECT 1 FROM paper_topics pt
                   WHERE pt.paper_id = d.paper_id AND pt.topic_id = %(topic)s))
         ORDER BY d.publication_year DESC, d.title
    """

    def __init__(self, app):
        super().__init__(app)
        self.topic_ids = {}

        self.keyword = QLineEdit()
        self.keyword.setPlaceholderText("Search by title or author")
        self.keyword.returnPressed.connect(self.refresh)
        self.topic_box = QComboBox()
        self.topic_box.setMinimumWidth(220)
        self.topic_box.currentIndexChanged.connect(lambda _index: self.refresh())

        bar = QHBoxLayout()
        bar.setSpacing(8)
        bar.addWidget(self.keyword, 1)
        bar.addWidget(label("Topic"))
        bar.addWidget(self.topic_box)
        bar.addWidget(button("Search", self.refresh, primary=True))
        bar.addWidget(button("Clear", self.clear))
        self.lay.addLayout(bar)

        self.table = DataTable()
        self.lay.addWidget(self.table, 1)
        self.lay.addLayout(button_row([
            ("Add Paper", self.add, True), ("Edit", self.edit), ("Delete", self.delete),
            ("Details", self.details), ("Save to My Library", self.save_to_library),
            ("Write Review", self.review), ("Add Note", self.note),
        ]))

    def refresh(self):
        topics = self.db.rows(TOPICS_SQL)
        self.topic_ids = {name: tid for tid, name in topics}
        current = self.topic_box.currentText()
        self.topic_box.blockSignals(True)
        self.topic_box.clear()
        self.topic_box.addItem("All topics")
        self.topic_box.addItems(list(self.topic_ids))
        index = self.topic_box.findText(current) if current in self.topic_ids else 0
        self.topic_box.setCurrentIndex(max(index, 0))
        self.topic_box.blockSignals(False)

        keyword = self.keyword.text().strip()
        cols, rows = self.db.query(self.SEARCH_SQL, {
            "kw": keyword, "pat": f"%{keyword}%",
            "topic": self.topic_ids.get(self.topic_box.currentText()),
        })
        self.table.load(cols, rows)

    def clear(self):
        self.keyword.clear()
        self.topic_box.setCurrentIndex(0)
        self.refresh()

    def add(self):
        self.form(None)

    def edit(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.form(pid)

    def form(self, paper_id):
        db = self.db
        initial = {}
        if paper_id is not None:
            title, abstract, year, venue, doi = db.rows(
                "SELECT title, abstract, publication_year, venue, doi FROM papers WHERE paper_id = %s",
                (paper_id,))[0]
            authors = [r[0] for r in db.rows(
                """SELECT a.full_name FROM paper_authors pa
                     JOIN authors a ON a.author_id = pa.author_id
                    WHERE pa.paper_id = %s ORDER BY pa.author_order""", (paper_id,))]
            topic_ids = [r[0] for r in db.rows(
                "SELECT topic_id FROM paper_topics WHERE paper_id = %s", (paper_id,))]
            initial = {"title": title, "abstract": abstract, "year": year, "venue": venue,
                       "doi": doi, "authors": ", ".join(authors), "topics": topic_ids}

        values = ask_form(self, "Edit Paper" if paper_id is not None else "Add Paper", [
            ("title", "Title", "entry"),
            ("year", "Publication year", "entry"),
            ("venue", "Venue (journal / conference)", "entry"),
            ("doi", "DOI (optional)", "entry"),
            ("authors", "Authors (comma-separated, in order)", "entry"),
            ("abstract", "Abstract", "text"),
            ("topics", "Topics (select several)", "multi", db.rows(TOPICS_SQL)),
        ], initial)
        if not values:
            return
        if not values["title"]:
            return warn(self, "Missing title", "Title is required.")
        try:
            year = int(values["year"])
        except ValueError:
            return warn(self, "Invalid year", "Publication year must be a number.")
        if not 1900 <= year <= 2100:
            return warn(self, "Invalid year", "Publication year must be between 1900 and 2100.")

        names = list(dict.fromkeys(n.strip() for n in values["authors"].split(",") if n.strip()))
        self.app.change(lambda: db.save_paper(
            paper_id, values["title"], values["abstract"] or None, year,
            values["venue"] or None, values["doi"] or None, names, values["topics"]))

    def delete(self):
        self.delete_row(self.table, "paper", "DELETE FROM papers WHERE paper_id = %s",
                        "Delete '{name}'?\n\nIts library entries, reviews, notes and citation links "
                        "will also be deleted.")

    def details(self):
        pid = self.app.pick(self.table, "paper")
        if pid is None:
            return
        title, abstract, year, venue, doi, authors, topics, cited, rating = self.db.rows(
            """SELECT p.title, p.abstract, p.publication_year, p.venue, p.doi,
                      d.authors, d.topics, fn_citation_count(p.paper_id), fn_average_rating(p.paper_id)
                 FROM papers p
                 JOIN v_paper_details d ON d.paper_id = p.paper_id
                WHERE p.paper_id = %s""", (pid,))[0]
        text = (f"Title: {title}\nAuthors: {authors or '-'}\nYear: {year}\n"
                f"Venue: {venue or '-'}\nDOI: {doi or '-'}\nTopics: {topics or '-'}\n"
                f"Times cited: {cited}\n"
                f"Average rating: {rating if rating is not None else 'not reviewed yet'}\n\n"
                f"Abstract:\n{abstract or '-'}")
        show_text(self, "Paper Details", text)

    def save_to_library(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.app.add_to_library(pid)

    def review(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.app.review_dialog(pid)

    def note(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.app.note_dialog(paper_id=pid)


# ======================================================================
class LibraryTab(Tab):
    def __init__(self, app):
        super().__init__(app)
        self.summary = label("", "summary")
        self.lay.addWidget(self.summary)
        self.table = DataTable()
        self.lay.addWidget(self.table, 1)
        self.lay.addLayout(button_row([
            ("Change Status", self.change_status, True),
            ("Remove from Library", self.remove_paper),
            ("Write / Edit Review", self.review), ("Add Note", self.note),
        ]))

    def refresh(self):
        uid = self.app.current_user_id
        if uid is None:
            self.table.load([], [])
            self.summary.setText("")
            return
        self.table.load(*self.db.query(
            """SELECT paper_id, title, publication_year, reading_status, added_date
                 FROM v_user_library
                WHERE user_id = %s
                ORDER BY added_date, title""", (uid,)))
        total, to_read, reading, done = self.db.rows(
            """SELECT fn_user_library_count(%s),
                      fn_user_library_count(%s, 'to_read'),
                      fn_user_library_count(%s, 'reading'),
                      fn_user_library_count(%s, 'completed')""", (uid,) * 4)[0]
        self.summary.setText(f"Saved {total}   ·   To read {to_read}   ·   "
                             f"Reading {reading}   ·   Completed {done}")

    def change_status(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.app.add_to_library(pid, current_status=self.table.selected_row()[3])

    def remove_paper(self):
        self.delete_row(self.table, "library entry",
                        "DELETE FROM library_papers WHERE user_id = %s AND paper_id = %s",
                        "Remove '{name}' from your library?",
                        extra=(self.app.current_user_id,))

    def review(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.app.review_dialog(pid)

    def note(self):
        pid = self.app.pick(self.table, "paper")
        if pid is not None:
            self.app.note_dialog(paper_id=pid)


# ======================================================================
class ReviewsNotesTab(Tab):
    def __init__(self, app):
        super().__init__(app)
        self.review_table = section_into(self.lay, "My literature reviews", [
            ("New Review", lambda: app.review_dialog(), True),
            ("Edit", self.edit_review), ("Delete", self.delete_review),
        ])
        self.note_table = section_into(self.lay, "My notes", [
            ("New Note", lambda: app.note_dialog(), True),
            ("Edit", self.edit_note), ("Delete", self.delete_note),
        ])

    def refresh(self):
        uid = self.app.current_user_id
        if uid is None:
            self.review_table.load([], [])
            self.note_table.load([], [])
            return
        self.review_table.load(*self.db.query(
            """SELECT r.review_id, p.title AS paper, r.rating, r.summary, r.review_date
                 FROM literature_reviews r
                 JOIN papers p ON p.paper_id = r.paper_id
                WHERE r.user_id = %s
                ORDER BY r.review_date DESC, r.review_id DESC""", (uid,)))
        self.note_table.load(*self.db.query(
            """SELECT n.note_id, p.title AS paper, n.note_text, n.created_at, n.updated_at
                 FROM paper_notes n
                 JOIN papers p ON p.paper_id = n.paper_id
                WHERE n.user_id = %s
                ORDER BY n.updated_at DESC, n.note_id DESC""", (uid,)))

    def edit_review(self):
        rid = self.app.pick(self.review_table, "review")
        if rid is not None:
            pid = self.db.rows("SELECT paper_id FROM literature_reviews WHERE review_id = %s", (rid,))[0][0]
            self.app.review_dialog(pid)

    def delete_review(self):
        self.delete_row(self.review_table, "review",
                        "DELETE FROM literature_reviews WHERE review_id = %s",
                        "Delete your review of '{name}'?")

    def edit_note(self):
        nid = self.app.pick(self.note_table, "note")
        if nid is not None:
            text = self.db.rows("SELECT note_text FROM paper_notes WHERE note_id = %s", (nid,))[0][0]
            self.app.note_dialog(note_id=nid, text=text)

    def delete_note(self):
        self.delete_row(self.note_table, "note", "DELETE FROM paper_notes WHERE note_id = %s",
                        "Delete the note on '{name}'?")


# ======================================================================
class CitationsTab(Tab):
    def __init__(self, app):
        super().__init__(app)
        self.links = section_into(self.lay, "Who cites whom", [
            ("Add Citation", self.add, True), ("Delete Citation", self.delete),
        ])
        self.stats = section_into(self.lay, "Citation statistics per paper")

    def refresh(self):
        self.links.load(*self.db.query(
            """SELECT c.citation_id, citing.title AS citing_paper, cited.title AS cited_paper
                 FROM citations c
                 JOIN papers citing ON citing.paper_id = c.citing_paper_id
                 JOIN papers cited  ON cited.paper_id  = c.cited_paper_id
                ORDER BY c.citation_id"""))
        self.stats.load(*self.db.query(
            """SELECT paper_id, title, publication_year, times_cited, references_made
                 FROM v_paper_citation_stats
                ORDER BY times_cited DESC, title"""))

    def add(self):
        options = self.app.paper_options()
        if len(options) < 2:
            return info(self, "Not enough papers", "Add at least two papers first.")
        values = ask_form(self, "Add Citation", [
            ("citing", "Citing paper (the one that cites)", "combo", options),
            ("cited", "Cited paper (the one being cited)", "combo", options),
        ])
        if not values:
            return
        citing, cited = parse_id(values["citing"]), parse_id(values["cited"])
        if citing == cited:
            return warn(self, "Invalid citation", "A paper cannot cite itself.")
        self.app.change(lambda: self.db.query(
            "INSERT INTO citations (citing_paper_id, cited_paper_id) VALUES (%s, %s)", (citing, cited)))

    def delete(self):
        self.delete_row(self.links, "citation", "DELETE FROM citations WHERE citation_id = %s",
                        "Delete the citation from '{name}'?")


# ======================================================================
class AuthorsTopicsTab(Tab):
    def __init__(self, app):
        super().__init__(app)
        row = QHBoxLayout()
        row.setSpacing(16)
        left, right = QVBoxLayout(), QVBoxLayout()
        self.authors = section_into(left, "Authors", [
            ("Add", self.add_author, True), ("Edit", self.edit_author), ("Delete", self.delete_author),
        ])
        self.topics = section_into(right, "Topics", [
            ("Add", self.add_topic, True), ("Edit", self.edit_topic), ("Delete", self.delete_topic),
        ])
        row.addLayout(left, 1)
        row.addLayout(right, 1)
        self.lay.addLayout(row, 1)

    def refresh(self):
        self.authors.load(*self.db.query(
            """SELECT a.author_id, a.full_name, a.affiliation, COUNT(pa.paper_id) AS papers
                 FROM authors a
                 LEFT JOIN paper_authors pa ON pa.author_id = a.author_id
                GROUP BY a.author_id, a.full_name, a.affiliation
                ORDER BY a.full_name"""))
        self.topics.load(*self.db.query(
            """SELECT t.topic_id, t.topic_name, t.description, COUNT(pt.paper_id) AS papers
                 FROM topics t
                 LEFT JOIN paper_topics pt ON pt.topic_id = t.topic_id
                GROUP BY t.topic_id, t.topic_name, t.description
                ORDER BY t.topic_name"""))

    # Authors
    def add_author(self):
        self.author_form(None)

    def edit_author(self):
        aid = self.app.pick(self.authors, "author")
        if aid is not None:
            self.author_form(aid)

    def author_form(self, author_id):
        initial = None
        if author_id is not None:
            row = self.authors.selected_row()
            initial = {"name": row[1], "affiliation": row[2]}
        values = ask_form(self, "Edit Author" if author_id is not None else "Add Author",
                          [("name", "Full name", "entry"), ("affiliation", "Affiliation", "entry")], initial)
        if not values:
            return
        if not values["name"]:
            return warn(self, "Missing name", "Author name is required.")
        name, affiliation = values["name"], values["affiliation"] or None
        if author_id is None:
            self.app.change(lambda: self.db.query(
                "INSERT INTO authors (full_name, affiliation) VALUES (%s, %s)", (name, affiliation)))
        else:
            self.app.change(lambda: self.db.query(
                "UPDATE authors SET full_name = %s, affiliation = %s WHERE author_id = %s",
                (name, affiliation, author_id)))

    def delete_author(self):
        self.delete_row(self.authors, "author", "DELETE FROM authors WHERE author_id = %s",
                        "Delete author '{name}'?\nThe author is removed from all papers; the papers stay.")

    # Topics
    def add_topic(self):
        self.topic_form(None)

    def edit_topic(self):
        tid = self.app.pick(self.topics, "topic")
        if tid is not None:
            self.topic_form(tid)

    def topic_form(self, topic_id):
        initial = None
        if topic_id is not None:
            row = self.topics.selected_row()
            initial = {"name": row[1], "description": row[2]}
        values = ask_form(self, "Edit Topic" if topic_id is not None else "Add Topic",
                          [("name", "Topic name", "entry"), ("description", "Description", "text")], initial)
        if not values:
            return
        if not values["name"]:
            return warn(self, "Missing name", "Topic name is required.")
        name, description = values["name"], values["description"] or None
        if topic_id is None:
            self.app.change(lambda: self.db.query(
                "INSERT INTO topics (topic_name, description) VALUES (%s, %s)", (name, description)))
        else:
            self.app.change(lambda: self.db.query(
                "UPDATE topics SET topic_name = %s, description = %s WHERE topic_id = %s",
                (name, description, topic_id)))

    def delete_topic(self):
        self.delete_row(self.topics, "topic", "DELETE FROM topics WHERE topic_id = %s",
                        "Delete topic '{name}'?\nPapers stay, but lose this topic.")


# ======================================================================
class ReportsTab(Tab):
    REPORTS = {
        "Papers per topic": """
            SELECT t.topic_name, COUNT(pt.paper_id) AS paper_count
              FROM topics t
              LEFT JOIN paper_topics pt ON pt.topic_id = t.topic_id
             GROUP BY t.topic_name
             ORDER BY paper_count DESC, t.topic_name""",
        "Topics with 2 or more papers": """
            SELECT t.topic_name, COUNT(*) AS paper_count
              FROM topics t
              JOIN paper_topics pt ON pt.topic_id = t.topic_id
             GROUP BY t.topic_name
            HAVING COUNT(*) >= 2
             ORDER BY paper_count DESC""",
        "Papers per publication year": """
            SELECT publication_year, COUNT(*) AS papers_published
              FROM papers
             GROUP BY publication_year
             ORDER BY publication_year""",
        "Most cited papers": """
            SELECT title, publication_year, times_cited, references_made
              FROM v_paper_citation_stats
             ORDER BY times_cited DESC, title""",
        "Papers never cited": """
            SELECT p.title, p.publication_year
              FROM papers p
              LEFT JOIN citations c ON c.cited_paper_id = p.paper_id
             WHERE c.citation_id IS NULL
             ORDER BY p.publication_year""",
        "Average rating per paper": """
            SELECT p.title, COUNT(r.review_id) AS review_count,
                   ROUND(AVG(r.rating), 2) AS avg_rating
              FROM papers p
              JOIN literature_reviews r ON r.paper_id = p.paper_id
             GROUP BY p.title
             ORDER BY avg_rating DESC, p.title""",
        "Papers not saved by any user": """
            SELECT title, publication_year
              FROM papers
             WHERE paper_id NOT IN (SELECT paper_id FROM library_papers)
             ORDER BY title""",
        "Authors with more than one paper": """
            SELECT a.full_name, COUNT(pa.paper_id) AS paper_count
              FROM authors a
              JOIN paper_authors pa ON pa.author_id = a.author_id
             GROUP BY a.author_id, a.full_name
            HAVING COUNT(pa.paper_id) > 1
             ORDER BY paper_count DESC, a.full_name""",
        "Reading status summary": """
            SELECT reading_status, COUNT(*) AS total
              FROM library_papers
             GROUP BY reading_status
             ORDER BY total DESC""",
    }

    def __init__(self, app):
        super().__init__(app)
        self.box = QComboBox()
        self.box.addItems(list(self.REPORTS))
        self.box.setMinimumWidth(320)
        self.box.currentIndexChanged.connect(lambda _index: self.refresh())
        bar = QHBoxLayout()
        bar.setSpacing(8)
        bar.addWidget(label("Report"))
        bar.addWidget(self.box, 1)
        bar.addWidget(button("Run", self.refresh, primary=True))
        self.lay.addLayout(bar)
        self.table = DataTable()
        self.lay.addWidget(self.table, 1)

    def refresh(self):
        self.table.load(*self.db.query(self.REPORTS[self.box.currentText()]))
