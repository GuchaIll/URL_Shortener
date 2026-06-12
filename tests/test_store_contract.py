"""Behavioral parity tests: every Store backend must satisfy the same contract.

Running both implementations through one parametrized suite guarantees the
in-memory test backend and the SQLite production backend can't silently diverge.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from app.store.base import Store
from app.store.memory import MemoryStore
from app.store.sqlite import SqliteStore

# Factories so each test gets a fresh, isolated store.
_BACKENDS: list[Callable[[], Store]] = [
    lambda: MemoryStore(),
    lambda: SqliteStore(path=":memory:"),
]


@pytest.fixture(params=_BACKENDS, ids=["memory", "sqlite"])
def store(request: pytest.FixtureRequest) -> Store:
    return request.param()


def test_create_starts_codes_at_one(store: Store) -> None:
    assert store.create("https://example.com/a").code == "1"


def test_create_allocates_sequential_codes(store: Store) -> None:
    codes = [store.create(f"https://example.com/{i}").code for i in range(3)]
    assert codes == ["1", "2", "3"]


def test_create_is_idempotent_and_does_not_advance_counter(store: Store) -> None:
    first = store.create("https://example.com/dup")
    again = store.create("https://example.com/dup")
    next_url = store.create("https://example.com/other")

    assert first.code == again.code == "1"
    assert next_url.code == "2"  # the duplicate did not consume a code


def test_create_sets_initial_stats(store: Store) -> None:
    link = store.create("https://example.com/a")
    assert link.hit_count == 0
    assert link.last_accessed_at is None
    assert link.created_at == link.updated_at


def test_lookup_roundtrips(store: Store) -> None:
    created = store.create("https://example.com/a")
    assert store.get_by_code(created.code).long_url == "https://example.com/a"
    assert store.get_by_long_url("https://example.com/a").code == created.code


def test_unknown_lookups_return_none(store: Store) -> None:
    assert store.get_by_code("missing") is None
    assert store.get_by_long_url("https://nope.test/") is None
    assert store.increment_hit_count("missing") is None


def test_increment_hit_count_accumulates(store: Store) -> None:
    code = store.create("https://example.com/a").code
    store.increment_hit_count(code)
    updated = store.increment_hit_count(code)

    assert updated.hit_count == 2
    assert updated.last_accessed_at is not None
    assert store.get_by_code(code).hit_count == 2
