"""SQLite store aligned with the `urls` schema in docs/Schema_API.MD.

The `id` autoincrement column is the Base62 source; `short_code` is derived from
it. `long_url` and `short_code` are UNIQUE so idempotency and lookup are enforced
at the DB level. Writes are serialized with a lock for safe concurrent use of the
single shared connection.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from threading import Lock

from app.shortener import encode
from app.store.base import Link

_SCHEMA = """
CREATE TABLE IF NOT EXISTS urls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    long_url TEXT NOT NULL UNIQUE,
    short_code TEXT NOT NULL UNIQUE,
    hit_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_accessed_at TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_urls_long_url ON urls(long_url);
CREATE UNIQUE INDEX IF NOT EXISTS idx_urls_short_code ON urls(short_code);
"""


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _row_to_link(row: sqlite3.Row) -> Link:
    return Link(
        code=row["short_code"],
        long_url=row["long_url"],
        hit_count=row["hit_count"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        last_accessed_at=row["last_accessed_at"],
    )


class SqliteStore:
    """File- or :memory:-backed store. `path=":memory:"` for tests."""

    def __init__(self, path: str = "links.db") -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        self._lock = Lock()

    def get_by_code(self, code: str) -> Link | None:
        row = self._conn.execute(
            "SELECT * FROM urls WHERE short_code = ?", (code,)
        ).fetchone()
        return _row_to_link(row) if row else None

    def get_by_long_url(self, long_url: str) -> Link | None:
        row = self._conn.execute(
            "SELECT * FROM urls WHERE long_url = ?", (long_url,)
        ).fetchone()
        return _row_to_link(row) if row else None

    def create(self, long_url: str) -> Link:
        with self._lock, self._conn:  # transaction: commit on success, rollback on error
            existing = self._conn.execute(
                "SELECT * FROM urls WHERE long_url = ?", (long_url,)
            ).fetchone()
            if existing is not None:
                return _row_to_link(existing)

            now = _utc_now()
            # Insert to obtain the autoincrement id, then derive short_code from it.
            # The empty placeholder is unique-safe because writes are serialized.
            cur = self._conn.execute(
                "INSERT INTO urls (long_url, short_code, hit_count, created_at, updated_at) "
                "VALUES (?, '', 0, ?, ?)",
                (long_url, now, now),
            )
            code = encode(int(cur.lastrowid))
            self._conn.execute(
                "UPDATE urls SET short_code = ? WHERE id = ?", (code, cur.lastrowid)
            )
            return Link(
                code=code,
                long_url=long_url,
                hit_count=0,
                created_at=now,
                updated_at=now,
                last_accessed_at=None,
            )

    def increment_hit_count(self, code: str) -> Link | None:
        with self._lock, self._conn:
            now = _utc_now()
            cur = self._conn.execute(
                "UPDATE urls SET hit_count = hit_count + 1, updated_at = ?, "
                "last_accessed_at = ? WHERE short_code = ?",
                (now, now, code),
            )
            if cur.rowcount == 0:
                return None
            row = self._conn.execute(
                "SELECT * FROM urls WHERE short_code = ?", (code,)
            ).fetchone()
            return _row_to_link(row)
