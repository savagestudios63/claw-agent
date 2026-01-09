import sqlite3
import threading
from pathlib import Path


class Database:
    def __init__(self, path: str = "data/claw.db"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._path = path
        self._lock = threading.Lock()
        self._init()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS drops (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    protocol TEXT,
                    url TEXT,
                    farm_url TEXT,
                    farm_type TEXT DEFAULT 'http',
                    contract TEXT,
                    description TEXT,
                    deadline TEXT,
                    reward TEXT,
                    found_at TEXT,
                    farmed INTEGER DEFAULT 0,
                    attempts INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS subscribers (
                    chat_id INTEGER PRIMARY KEY,
                    added_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def save_drop(self, drop: dict):
        with self._lock:
            with self._conn() as conn:
                conn.execute("""
                    INSERT OR IGNORE INTO drops
                    (id, name, protocol, url, farm_url, farm_type, contract, description, deadline, reward, found_at)
                    VALUES (:id, :name, :protocol, :url, :farm_url, :farm_type, :contract, :description, :deadline, :reward, :found_at)
                """, {
                    "id": drop.get("id"),
                    "name": drop.get("name"),
                    "protocol": drop.get("protocol"),
                    "url": drop.get("url"),
                    "farm_url": drop.get("farm_url"),
                    "farm_type": drop.get("farm_type", "http"),
                    "contract": drop.get("contract"),
                    "description": drop.get("description"),
                    "deadline": drop.get("deadline"),
                    "reward": drop.get("reward"),
                    "found_at": drop.get("found_at"),
                })

    def get_pending_drops(self, limit: int = 10) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM drops WHERE farmed = 0 AND attempts < 3 ORDER BY found_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_recent_drops(self, limit: int = 5) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM drops ORDER BY found_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def mark_farmed(self, drop_id: str):
        with self._lock:
            with self._conn() as conn:
                conn.execute("UPDATE drops SET farmed = 1 WHERE id = ?", (drop_id,))

    def increment_attempts(self, drop_id: str):
        with self._lock:
            with self._conn() as conn:
                conn.execute("UPDATE drops SET attempts = attempts + 1 WHERE id = ?", (drop_id,))

    def add_subscriber(self, chat_id: int):
        with self._lock:
            with self._conn() as conn:
                conn.execute("INSERT OR IGNORE INTO subscribers (chat_id) VALUES (?)", (chat_id,))

    def remove_subscriber(self, chat_id: int):
        with self._lock:
            with self._conn() as conn:
                conn.execute("DELETE FROM subscribers WHERE chat_id = ?", (chat_id,))

    def get_subscribers(self) -> list[int]:
        with self._conn() as conn:
            rows = conn.execute("SELECT chat_id FROM subscribers").fetchall()
        return [r["chat_id"] for r in rows]

    def get_stats(self) -> dict:
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM drops").fetchone()[0]
            farmed = conn.execute("SELECT COUNT(*) FROM drops WHERE farmed = 1").fetchone()[0]
            pending = conn.execute("SELECT COUNT(*) FROM drops WHERE farmed = 0 AND attempts < 3").fetchone()[0]
            subs = conn.execute("SELECT COUNT(*) FROM subscribers").fetchone()[0]
        return {"total_drops": total, "farmed": farmed, "pending": pending, "subscribers": subs}
