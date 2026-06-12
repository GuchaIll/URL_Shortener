"""In-memory store used by tests and zero-setup local runs."""

from __future__ import annotations

from datetime import UTC, datetime
from itertools import count
from threading import Lock

from app.shortener import encode
from app.store.base import Link


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class MemoryStore:
    """Thread-safe dict-backed store with idempotent long URL reuse."""

    def __init__(self) -> None:
        self._by_code: dict[str, Link] = {}
        self._by_url: dict[str, str] = {}
        self._counter = count(1)
        self._lock = Lock()

    def get_by_code(self, code: str) -> Link | None:
        with self._lock:
            return self._by_code.get(code)

    def get_by_long_url(self, long_url: str) -> Link | None:
        with self._lock:
            code = self._by_url.get(long_url)
            return self._by_code.get(code) if code else None

    def create(self, long_url: str) -> Link:
        with self._lock:
            existing_code = self._by_url.get(long_url)
            if existing_code is not None:
                return self._by_code[existing_code]

            now = _utc_now()
            code = encode(next(self._counter))
            link = Link(
                code=code,
                long_url=long_url,
                hit_count=0,
                created_at=now,
                updated_at=now,
                last_accessed_at=None,
            )
            self._by_code[code] = link
            self._by_url[long_url] = code
            return link

    def increment_hit_count(self, code: str) -> Link | None:
        with self._lock:
            link = self._by_code.get(code)
            if link is None:
                return None

            now = _utc_now()
            link.hit_count += 1
            link.updated_at = now
            link.last_accessed_at = now
            return link
