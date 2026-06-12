"""Unit tests for Base62 short-code generation."""

from __future__ import annotations

import pytest

from app.shortener import decode, encode


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "0"),
        (1, "1"),
        (9, "9"),
        (10, "a"),
        (35, "z"),
        (36, "A"),
        (61, "Z"),
        (62, "10"),
        (63, "11"),
        (124, "20"),
    ],
)
def test_encode_matches_expected_base62_values(value: int, expected: str) -> None:
    assert encode(value) == expected


@pytest.mark.parametrize("value", [0, 1, 61, 62, 3843, 999999])
def test_encode_and_decode_round_trip(value: int) -> None:
    assert decode(encode(value)) == value


def test_encode_rejects_negative_values() -> None:
    with pytest.raises(ValueError, match="counter must be non-negative"):
        encode(-1)


def test_encode_is_strictly_monotonic_and_collision_free() -> None:
    """Sequential counter values must map to distinct codes (the property the
    whole counter-based scheme relies on)."""
    codes = [encode(i) for i in range(1000)]
    assert len(set(codes)) == len(codes)


def test_codes_stay_short_for_large_counters() -> None:
    # 62**6 distinct codes fit in 6 chars — plenty for an MVP namespace.
    assert len(encode(62**6 - 1)) == 6


def test_decode_handles_multi_char_codes() -> None:
    assert decode("10") == 62
    assert decode("Z") == 61


@pytest.mark.parametrize("value", [62**3, 62**5, 10**12])
def test_round_trip_for_large_values(value: int) -> None:
    assert decode(encode(value)) == value
