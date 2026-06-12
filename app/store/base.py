"""Storage abstraction for pluggable URL persistence backends."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Link:
    """One shortened URL mapping plus lightweight stats metadata."""

    code: str
    long_url: str
    hit_count: int
    created_at: str
    updated_at: str
    last_accessed_at: str | None = None


class Store:
    """Persistence contract used by the FastAPI layer."""

    def get_by_code(self, code: str) -> Link | None:
        raise NotImplementedError

    def get_by_long_url(self, long_url: str) -> Link | None:
        raise NotImplementedError

    def create(self, long_url: str) -> Link:
        raise NotImplementedError

    def increment_hit_count(self, code: str) -> Link | None:
        raise NotImplementedError
