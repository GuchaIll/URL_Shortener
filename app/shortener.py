"""Short-code generation: base62 encoding of an integer counter.

Encoding a monotonic counter gives short, collision-free codes. The counter
itself must be allocated atomically by the Store (DB sequence / autoincrement),
not here — this module is pure and stateless.
"""

from __future__ import annotations

_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_BASE = len(_ALPHABET)


def encode(n: int) -> str:
    """Encode a non-negative integer as a base62 string."""
    if n < 0:
        raise ValueError("counter must be non-negative")
    if n == 0:
        return _ALPHABET[0]
    out: list[str] = []
    while n:
        n, rem = divmod(n, _BASE)
        out.append(_ALPHABET[rem])
    return "".join(reversed(out))


def decode(code: str) -> int:
    """Inverse of `encode` (handy for tests / debugging)."""
    n = 0
    for ch in code:
        n = n * _BASE + _ALPHABET.index(ch)
    return n
