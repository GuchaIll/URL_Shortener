"""Contract tests for SqliteStore against the urls schema (in-memory DB)."""

from __future__ import annotations

import pytest

from app.store.sqlite import SqliteStore


@pytest.fixture
def store() -> SqliteStore:
    return SqliteStore(path=":memory:")


def test_create_derives_base62_code_from_id(store: SqliteStore) -> None:
    link = store.create("https://example.com/a")
    assert link.code == "1"  # first id -> base62 "1"
    assert link.long_url == "https://example.com/a"
    assert link.hit_count == 0
    assert link.last_accessed_at is None
    assert link.created_at == link.updated_at


def test_create_is_idempotent_on_long_url(store: SqliteStore) -> None:
    a = store.create("https://example.com/x")
    b = store.create("https://example.com/x")
    assert a.code == b.code


def test_codes_increment_across_distinct_urls(store: SqliteStore) -> None:
    first = store.create("https://example.com/1")
    second = store.create("https://example.com/2")
    assert (first.code, second.code) == ("1", "2")


def test_get_by_code_and_long_url_roundtrip(store: SqliteStore) -> None:
    created = store.create("https://example.com/a")
    assert store.get_by_code(created.code).long_url == created.long_url
    assert store.get_by_long_url(created.long_url).code == created.code


def test_unknown_lookups_return_none(store: SqliteStore) -> None:
    assert store.get_by_code("zzz") is None
    assert store.get_by_long_url("https://nope.test") is None
    assert store.increment_hit_count("zzz") is None


def test_increment_hit_count_updates_stats(store: SqliteStore) -> None:
    code = store.create("https://example.com/a").code
    updated = store.increment_hit_count(code)
    assert updated.hit_count == 1
    assert updated.last_accessed_at is not None
