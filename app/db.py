"""
ResearchHub database access layer (psycopg2).

Every call runs in its own transaction: it commits on success and rolls back
on failure, so the connection never stays in a broken state.
"""
import psycopg2


class Database:
    def __init__(self):
        self.conn = None

    def connect(self, host, port, dbname, user, password):
        self.conn = psycopg2.connect(host=host, port=int(port), dbname=dbname,
                                     user=user, password=password, connect_timeout=5)
        try:  # make sure the ResearchHub schema is there
            self.query("SELECT 1 FROM papers LIMIT 1")
            self.query("SELECT 1 FROM v_paper_details LIMIT 1")
            self.query("SELECT fn_citation_count(0)")
        except Exception:
            self.close()
            raise

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def _tx(self, work):
        """Run work(cursor) as one transaction: all or nothing."""
        try:
            with self.conn.cursor() as cur:
                result = work(cur)
            self.conn.commit()
            return result
        except Exception:
            self.conn.rollback()
            raise

    def query(self, sql, params=None):
        """Run any statement. Returns (columns, rows); empty lists when there is no result set."""
        def work(cur):
            cur.execute(sql, params)
            if not cur.description:
                return [], []
            return [d[0] for d in cur.description], cur.fetchall()
        return self._tx(work)

    def rows(self, sql, params=None):
        return self.query(sql, params)[1]

    def save_paper(self, paper_id, title, abstract, year, venue, doi, author_names, topic_ids):
        """
        Insert a paper (paper_id is None) or update it, then replace its author and
        topic links, all in one transaction. Authors are matched by name
        (case-insensitive) and created when unknown.
        """
        def work(cur):
            if paper_id is None:
                cur.execute("""INSERT INTO papers (title, abstract, publication_year, venue, doi)
                               VALUES (%s, %s, %s, %s, %s) RETURNING paper_id""",
                            (title, abstract, year, venue, doi))
                pid = cur.fetchone()[0]
            else:
                pid = paper_id
                cur.execute("""UPDATE papers SET title = %s, abstract = %s, publication_year = %s,
                                      venue = %s, doi = %s
                               WHERE paper_id = %s""", (title, abstract, year, venue, doi, pid))
                cur.execute("DELETE FROM paper_authors WHERE paper_id = %s", (pid,))
                cur.execute("DELETE FROM paper_topics WHERE paper_id = %s", (pid,))

            for order, name in enumerate(author_names, start=1):
                cur.execute("""SELECT author_id FROM authors
                               WHERE LOWER(full_name) = LOWER(%s) ORDER BY author_id LIMIT 1""", (name,))
                found = cur.fetchone()
                if found:
                    author_id = found[0]
                else:
                    cur.execute("INSERT INTO authors (full_name) VALUES (%s) RETURNING author_id", (name,))
                    author_id = cur.fetchone()[0]
                cur.execute("""INSERT INTO paper_authors (paper_id, author_id, author_order)
                               VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""", (pid, author_id, order))

            for topic_id in topic_ids:
                cur.execute("""INSERT INTO paper_topics (paper_id, topic_id) VALUES (%s, %s)
                               ON CONFLICT DO NOTHING""", (pid, topic_id))
            return pid

        return self._tx(work)

    # ------------------------------------------------------------------
    # Accounts (see 06_accounts.sql)
    # ------------------------------------------------------------------
    def find_verified_user(self, email):
        """(user_id, password_hash, full_name, role) for a verified account, or None."""
        rows = self.rows("""SELECT user_id, password_hash, full_name, role FROM users
                            WHERE LOWER(email) = %s AND is_verified""", (email,))
        return rows[0] if rows else None

    def account_status(self, email):
        """None (no account), 'verified' (has a password) or 'legacy' (old user without a password)."""
        rows = self.rows("SELECT password_hash IS NOT NULL FROM users WHERE LOWER(email) = %s", (email,))
        if not rows:
            return None
        return "verified" if rows[0][0] else "legacy"

    def user_by_id(self, user_id):
        return self.rows("SELECT user_id, full_name, role FROM users WHERE user_id = %s", (user_id,))[0]
    def save_pending(self, email, full_name, role, password_hash, code_hash, ttl_minutes):
        """Store or replace a sign-up waiting for its code. Also removes expired sign-ups."""
        def work(cur):
            cur.execute("DELETE FROM pending_signups WHERE expires_at < CURRENT_TIMESTAMP")
            cur.execute("""INSERT INTO pending_signups
                               (email, full_name, role, password_hash, code_hash, attempts, expires_at)
                           VALUES (%s, %s, %s, %s, %s, 0,
                                   CURRENT_TIMESTAMP + (%s * INTERVAL '1 minute'))
                           ON CONFLICT (email) DO UPDATE
                              SET full_name = EXCLUDED.full_name, role = EXCLUDED.role,
                                  password_hash = EXCLUDED.password_hash,
                                  code_hash = EXCLUDED.code_hash, attempts = 0,
                                  expires_at = EXCLUDED.expires_at""",
                        (email, full_name, role, password_hash, code_hash, ttl_minutes))
        self._tx(work)

    def get_pending(self, email):
        """(code_hash, attempts, is_fresh) for a waiting sign-up, or None."""
        rows = self.rows("""SELECT code_hash, attempts, expires_at > CURRENT_TIMESTAMP
                              FROM pending_signups WHERE email = %s""", (email,))
        return rows[0] if rows else None

    def bump_attempts(self, email):
        self.query("UPDATE pending_signups SET attempts = attempts + 1 WHERE email = %s", (email,))

    def delete_pending(self, email):
        self.query("DELETE FROM pending_signups WHERE email = %s", (email,))

    def finish_signup(self, email):
        """
        Confirm a sign-up. An old account with the same email (no password yet) is claimed,
        keeping its user_id and history; otherwise a new user is created. Returns the user_id.
        """
        def work(cur):
            cur.execute("""UPDATE users u
                              SET full_name = p.full_name, role = p.role,
                                  password_hash = p.password_hash,
                                  is_verified = TRUE, verified_at = CURRENT_TIMESTAMP
                             FROM pending_signups p
                            WHERE p.email = %s AND LOWER(u.email) = p.email
                        RETURNING u.user_id""", (email,))
            row = cur.fetchone()
            if row is None:
                cur.execute("""INSERT INTO users (full_name, email, role, password_hash,
                                                  is_verified, verified_at)
                               SELECT full_name, email, role, password_hash, TRUE, CURRENT_TIMESTAMP
                                 FROM pending_signups WHERE email = %s
                               RETURNING user_id""", (email,))
                row = cur.fetchone()
            cur.execute("DELETE FROM pending_signups WHERE email = %s", (email,))
            return row[0] if row else None
        return self._tx(work)

    def refresh_pending(self, email, code_hash, ttl_minutes):
        """Give a waiting sign-up a new code and a fresh expiry time."""
        self.query("""UPDATE pending_signups
                         SET code_hash = %s, attempts = 0,
                             expires_at = CURRENT_TIMESTAMP + (%s * INTERVAL '1 minute')
                       WHERE email = %s""", (code_hash, ttl_minutes, email))
