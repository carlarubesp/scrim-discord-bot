import datetime
import os
import sqlite3
from dataclasses import dataclass

SCHEMA = """
CREATE TABLE IF NOT EXISTS scrims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id INTEGER NOT NULL,
    message_id INTEGER,
    opponent TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    reminded INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    opponent TEXT NOT NULL,
    our_score INTEGER NOT NULL,
    their_score INTEGER NOT NULL,
    played_at TEXT NOT NULL
);
"""


@dataclass
class Scrim:
    id: int
    channel_id: int
    message_id: int | None
    opponent: str
    starts_at: datetime.datetime


@dataclass
class Result:
    opponent: str
    our_score: int
    their_score: int
    played_at: datetime.datetime


class Database:
    def __init__(self, path: str):
        if path != ":memory:":
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)

    def add_scrim(self, channel_id: int, opponent: str, starts_at: datetime.datetime) -> int:
        cursor = self.conn.execute(
            "INSERT INTO scrims (channel_id, opponent, starts_at) VALUES (?, ?, ?)",
            (channel_id, opponent, starts_at.isoformat()),
        )
        self.conn.commit()
        return cursor.lastrowid

    def set_scrim_message(self, scrim_id: int, message_id: int) -> None:
        self.conn.execute("UPDATE scrims SET message_id = ? WHERE id = ?", (message_id, scrim_id))
        self.conn.commit()

    def scrims_to_remind(self, now: datetime.datetime, minutes_before: int) -> list[Scrim]:
        """Scrims starting within the next `minutes_before` minutes that haven't been reminded yet."""
        until = now + datetime.timedelta(minutes=minutes_before)
        rows = self.conn.execute(
            "SELECT id, channel_id, message_id, opponent, starts_at FROM scrims "
            "WHERE reminded = 0 AND starts_at > ? AND starts_at <= ? ORDER BY starts_at",
            (now.isoformat(), until.isoformat()),
        ).fetchall()
        return [self._scrim(row) for row in rows]

    def mark_reminded(self, scrim_id: int) -> None:
        self.conn.execute("UPDATE scrims SET reminded = 1 WHERE id = ?", (scrim_id,))
        self.conn.commit()

    def upcoming_scrims(self, now: datetime.datetime, limit: int = 10) -> list[Scrim]:
        rows = self.conn.execute(
            "SELECT id, channel_id, message_id, opponent, starts_at FROM scrims WHERE starts_at > ? ORDER BY starts_at LIMIT ?",
            (now.isoformat(), limit),
        ).fetchall()
        return [self._scrim(row) for row in rows]

    def add_result(self, opponent: str, ours: int, theirs: int, played_at: datetime.datetime) -> None:
        self.conn.execute(
            "INSERT INTO results (opponent, our_score, their_score, played_at) VALUES (?, ?, ?, ?)",
            (opponent, ours, theirs, played_at.isoformat()),
        )
        self.conn.commit()

    def results(self, opponent: str | None = None, limit: int | None = None) -> list[Result]:
        query = "SELECT opponent, our_score, their_score, played_at FROM results"
        params: list = []
        if opponent:
            query += " WHERE opponent = ? COLLATE NOCASE"
            params.append(opponent)
        query += " ORDER BY played_at DESC"
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        rows = self.conn.execute(query, params).fetchall()
        return [Result(row[0], row[1], row[2], datetime.datetime.fromisoformat(row[3])) for row in rows]

    @staticmethod
    def _scrim(row) -> Scrim:
        return Scrim(row[0], row[1], row[2], row[3], datetime.datetime.fromisoformat(row[4]))
