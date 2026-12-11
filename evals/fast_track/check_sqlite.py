"""Check foreign-key enforcement on the given SQLite connection factory."""

import sqlite3
from collections.abc import Callable


def rejects_orphan(connect: Callable[[], sqlite3.Connection]) -> bool:
    db = connect()
    try:
        db.executescript(
            "CREATE TABLE parent(id INTEGER PRIMARY KEY);"
            "CREATE TABLE child(parent_id INTEGER REFERENCES parent(id));"
        )
        try:
            db.execute("INSERT INTO child VALUES (1)")
        except sqlite3.IntegrityError:
            return True
        return False
    finally:
        db.close()
