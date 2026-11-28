
"""Step 3: search and read emails with SQL in a SQLite database file.

data/mock_emails.db holds step 2's three mock emails as rows in a table.
"""

import json
import re
import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE emails (
    id INTEGER PRIMARY KEY, date TEXT, sender TEXT, to_addrs TEXT, cc_addrs TEXT,
    subject TEXT, body TEXT);
CREATE VIRTUAL TABLE emails_fts USING fts5(
    subject, body, content='emails', content_rowid='id');
"""


class EmailStore:
    """Read-only queries over one SQLite connection shared by all tool calls."""

    def __init__(self, connection, description):
        connection.row_factory = sqlite3.Row
        self._connection = connection
        self._lock = threading.Lock()
        self.description = description

    def _query(self, sql, parameters=()):
        """Run one SQL query and return its rows as a list."""
        with self._lock:
            return self._connection.execute(sql, parameters).fetchall()

    def search(self, query, limit):
        sql = """
            SELECT e.id, e.date, e.sender, e.subject,
                   snippet(emails_fts, 1, '[', ']', '...', 24) AS snippet
            FROM emails_fts JOIN emails e ON e.id = emails_fts.rowid
            WHERE emails_fts MATCH ?
            ORDER BY rank LIMIT ?
        """
        try:
            rows = self._query(sql, (query, limit))
        except sqlite3.OperationalError:
            quoted = " ".join(f'"{word}"' for word in re.findall(r"\w+", query))
            if not quoted:
                return []
            rows = self._query(sql, (quoted, limit))

        return [
            {
                "id": row["id"],
                "date": row["date"],
                "sender": row["sender"],
                "subject": row["subject"] or "(no subject)",
                "snippet": (row["snippet"] or "")[:400],
            }
            for row in rows
        ]

    def get(self, email_id):
        """Return the email with this id, or None when no email has it."""

        sql = """
            SELECT id, date, sender, to_addrs, cc_addrs, subject, body
            FROM emails
            WHERE id = ?
        """

        rows = self._query(sql, (email_id,))

        if not rows:
            return None

        row = rows[0]

        return {
            "id": row["id"],
            "date": row["date"],
            "sender": row["sender"],
            "to": json.loads(row["to_addrs"] or "[]"),
            "cc": json.loads(row["cc_addrs"] or "[]"),
            "subject": row["subject"] or "(no subject)",
            "body": row["body"],
        }


MOCK_DATABASE = Path(__file__).resolve().parents[3] / "data" / "mock_emails.db"


def open_mock_file():
    """Open data/mock_emails.db in read-only mode."""
    connection = sqlite3.connect(
        f"{MOCK_DATABASE.as_uri()}?mode=ro",
        uri=True,
        check_same_thread=False
    )
    return EmailStore(connection, "3 synthetic emails in data/mock_emails.db")
