"""Conversations and messages in SQLite.

Status: "ai" (the AI answers) -> "waiting" (a person is needed) -> "human" (a person replied) -> "closed".
Once a conversation leaves "ai", the AI never answers in it again.
"""
import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
  id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ai',
  risk INTEGER NOT NULL DEFAULT 0, reasons TEXT NOT NULL DEFAULT '[]', anger INTEGER NOT NULL DEFAULT 1,
  emotion TEXT NOT NULL DEFAULT 'neutral', updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL REFERENCES conversations(id),
  sender TEXT NOT NULL, text TEXT NOT NULL, details TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "support.db"
        with closing(self._open()) as db, db:
            db.executescript(SCHEMA)

    def _open(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def create(self, customer_id: str) -> str:
        conversation_id = uuid.uuid4().hex
        with closing(self._open()) as db, db:
            db.execute("INSERT INTO conversations (id, customer_id, updated_at) VALUES (?, ?, ?)",
                       (conversation_id, customer_id, now()))
        return conversation_id

    def get(self, conversation_id: str) -> dict | None:
        with closing(self._open()) as db:
            row = db.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
            if row is None:
                return None
            messages = db.execute("SELECT sender, text, details, created_at FROM messages "
                                  "WHERE conversation_id = ? ORDER BY id", (conversation_id,)).fetchall()
        return {**dict(row), "reasons": json.loads(row["reasons"]),
                "messages": [{**dict(m), "details": json.loads(m["details"])} for m in messages]}

    def add_message(self, conversation_id: str, sender: str, text: str, details: dict | None = None) -> None:
        with closing(self._open()) as db, db:
            db.execute("INSERT INTO messages (conversation_id, sender, text, details, created_at) VALUES (?, ?, ?, ?, ?)",
                       (conversation_id, sender, text, json.dumps(details or {}), now()))
            db.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now(), conversation_id))

    def update(self, conversation_id: str, **fields) -> None:
        allowed = {"status", "risk", "reasons", "anger", "emotion"}
        assert set(fields) <= allowed
        if "reasons" in fields:
            fields["reasons"] = json.dumps(fields["reasons"])
        columns = ", ".join(f"{name} = ?" for name in fields)
        with closing(self._open()) as db, db:
            db.execute(f"UPDATE conversations SET {columns}, updated_at = ? WHERE id = ?",
                       (*fields.values(), now(), conversation_id))

    def list_all(self, limit: int = 200) -> list[dict]:
        """Every chat for the admin screen: waiting ones first (highest risk first), then the most recent."""
        with closing(self._open()) as db:
            rows = db.execute(
                "SELECT c.*, count(m.id) AS message_count, "
                "(SELECT text FROM messages WHERE conversation_id = c.id ORDER BY id DESC LIMIT 1) AS last_text "
                "FROM conversations c JOIN messages m ON m.conversation_id = c.id GROUP BY c.id "
                "ORDER BY c.status = 'waiting' DESC, CASE WHEN c.status = 'waiting' THEN c.risk END DESC, "
                "c.updated_at DESC LIMIT ?", (limit,)).fetchall()
        return [{**dict(r), "reasons": json.loads(r["reasons"])} for r in rows]
