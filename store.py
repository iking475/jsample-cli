"""sqlite store for sampled jsonl rows."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager

LABEL_KEYS = ("label", "target", "class", "category")

SCHEMA = """
CREATE TABLE IF NOT EXISTS samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    label TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS samples_label_idx ON samples (label);
"""


def pick_label(row, key=None):
    """Return the label for a row, falling back to ``unlabeled``."""
    if key is not None:
        value = row.get(key)
        return str(value) if value is not None else "unlabeled"
    for candidate in LABEL_KEYS:
        if candidate in row:
            return str(row[candidate])
    return "unlabeled"


@contextmanager
def open_store(path):
    """Open the sqlite sample store, creating the schema when needed."""
    conn = sqlite3.connect(str(path))
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def write_samples(conn, source, rows, key=None):
    """Insert rows and return how many were written."""
    payload = [
        (str(source), pick_label(row, key), json.dumps(row, sort_keys=True))
        for row in rows
    ]
    conn.executemany(
        "INSERT INTO samples (source, label, payload) VALUES (?, ?, ?)",
        payload,
    )
    return len(payload)


def label_counts(conn):
    """Label histogram for everything currently stored."""
    cursor = conn.execute(
        "SELECT label, COUNT(*) FROM samples GROUP BY label ORDER BY label"
    )
    return dict(cursor.fetchall())


def drop_samples(conn, source=None):
    """Delete one source, or the whole store when source is None."""
    if source is None:
        conn.execute("DELETE FROM samples")
    else:
        conn.execute("DELETE FROM samples WHERE source = ?", (str(source),))
