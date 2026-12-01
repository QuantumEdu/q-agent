"""SQLite storage for a support-ticket workflow."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

SLA_HOURS = {"CRITICAL": 2, "HIGH": 8, "MEDIUM": 24, "LOW": 72}
_PREVIOUS_STATE = {
    "IN_PROGRESS": "OPEN",
    "RESOLVED": "IN_PROGRESS",
    "CLOSED": "RESOLVED",
}


@contextmanager
def _connection(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    with (
        closing(sqlite3.connect(db_path, timeout=15.0)) as connection,
        connection,
    ):
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = NORMAL")
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection


def initialize(db_path: str | Path) -> None:
    with _connection(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                priority TEXT NOT NULL,
                state TEXT NOT NULL,
                opened_at TEXT NOT NULL,
                due_at TEXT NOT NULL
            )
            """
        )


def create_ticket(
    db_path: str | Path, title: str, priority: str, opened_at: datetime
) -> int:
    if priority not in SLA_HOURS:
        raise ValueError(f"unknown priority: {priority}")
    due_at = opened_at + timedelta(hours=SLA_HOURS[priority])
    with _connection(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO tickets (title, priority, state, opened_at, due_at)
            VALUES (?, ?, 'OPEN', ?, ?)
            """,
            (title, priority, opened_at.isoformat(), due_at.isoformat()),
        )
        return int(cursor.lastrowid)


def transition_ticket(
    db_path: str | Path, ticket_id: int, new_state: str
) -> None:
    """Advance an existing ticket by one lifecycle step."""
    if not isinstance(new_state, str) or new_state not in _PREVIOUS_STATE:
        raise ValueError(f"invalid target state: {new_state!r}")

    with _connection(db_path) as connection:
        cursor = connection.execute(
            "UPDATE tickets SET state = ? WHERE id = ? AND state = ?",
            (new_state, ticket_id, _PREVIOUS_STATE[new_state]),
        )
        if cursor.rowcount != 1:
            raise ValueError(f"ticket {ticket_id}: cannot enter {new_state}")


def _as_utc(timestamp: datetime) -> datetime:
    if timestamp.utcoffset() is None:
        # Interpret legacy naive timestamps as UTC.
        return timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(timezone.utc)


def overdue_ticket_ids(db_path: str | Path, now: datetime) -> list[int]:
    """Return active ticket IDs whose recorded due time has passed."""
    cutoff = _as_utc(now)
    with _connection(db_path) as connection:
        rows = connection.execute(
            "SELECT id, due_at FROM tickets "
            "WHERE state NOT IN (?, ?) ORDER BY id",
            ("RESOLVED", "CLOSED"),
        )
        return [
            row["id"]
            for row in rows
            if _as_utc(datetime.fromisoformat(row["due_at"])) < cutoff
        ]
