# Schema and API Design

This document turns the requirements in [requirements.md](/Users/guchaill/Coding/interview/docs/requirements.md) and [ARCHITECTURE.MD](/Users/guchaill/Coding/interview/docs/ARCHITECTURE.MD) into a first-pass backend contract for the URL shortener.

## Goals

- Accept a long URL and return a deterministic shortened URL.
- Keep the mapping idempotent: the same long URL always returns the same code.
- Redirect quickly from `/{code}` to the original URL.
- Support pluggable persistence behind a storage interface.
- Track redirect usage with a hit counter on the URL table.

## Data Model

We only need one core table for the MVP.

### `urls`

| Column | Type | Constraints | Purpose |
|--------|------|-------------|---------|
| `id` | integer | primary key autoincrement | Internal monotonic counter used as the Base62 source |
| `long_url` | text | not null, unique | Canonical original URL |
| `short_code` | text | not null, unique | Public lookup code derived from `id` |
| `hit_count` | integer | not null, default `0` | Redirect counter for analytics/basic stats |
| `created_at` | text/datetime | not null | Creation timestamp in UTC |
| `updated_at` | text/datetime | not null | Last metadata update in UTC |
| `last_accessed_at` | text/datetime | nullable | Last successful redirect timestamp in UTC |

### Why this shape

- `id` gives us a simple monotonic sequence for Base62 generation.
- `long_url` is unique so repeated submissions are idempotent.
- `short_code` is unique so redirect lookup is O(log n) with an index.
- `hit_count` lives directly on the table because the requirement only asks for a counter, not event-level analytics.

### Indexes

- unique index on `long_url`
- unique index on `short_code`

### SQLite DDL

```sql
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
```

## API Design

Base path is root-level for the core flows described in the architecture doc.

### `POST /shorten`

Creates or reuses a short URL for the submitted long URL.

Request body:

```json
{
  "url": "https://example.com/articles/designing-systems"
}
```

Success response `201 Created` for a new mapping, `200 OK` for an existing mapping:

```json
{
  "code": "b9",
  "short_url": "http://localhost:8000/b9",
  "long_url": "https://example.com/articles/designing-systems",
  "hit_count": 0,
  "created_at": "2026-06-12T14:30:00Z"
}
```

Behavior:

- Validate the URL shape with Pydantic/`AnyHttpUrl`.
- Normalize by trimming whitespace.
- Check storage by `long_url`.
- If present, return the existing record.
- If absent, create a row, derive `short_code` from the generated `id`, persist it, and return the new record.

### `GET /{code}`

Resolves the short code and redirects to the original URL.

Success response:

- `302 Temporary Redirect` with `Location: <long_url>`

Behavior:

- Lookup by `short_code`.
- If found, increment `hit_count` and set `last_accessed_at`.
- Return redirect response.
- If not found, return `404`.



### `GET /urls/{code}`

Returns metadata for review/debugging and exposes the hit counter directly.

Success response `200 OK`:

```json
{
  "code": "b9",
  "short_url": "http://localhost:8000/b9",
  "long_url": "https://example.com/articles/designing-systems",
  "hit_count": 12,
  "created_at": "2026-06-12T14:30:00Z",
  "last_accessed_at": "2026-06-12T15:02:11Z"
}
```

This endpoint is not strictly required by the original prompt, but it makes the hit counter observable without querying the database directly.

## Storage Interface

To match the strategy-pattern requirement, the API depends on an abstract store contract instead of SQLite directly.

Required store operations:

- `get_by_long_url(long_url)`
- `get_by_code(short_code)`
- `create(long_url)`
- `increment_hit_count(short_code)`

Implementations:

- `SQLiteUrlStore`: default production-like backend
- `InMemoryUrlStore`: fast stub for tests and local experimentation

## Short Code Strategy

- Use Base62 alphabet: `0-9`, `a-z`, `A-Z`
- Encode the database-generated integer `id`
- Examples:
  - `1 -> "1"`
  - `61 -> "Z"`
  - `62 -> "10"`

Why not hash the URL:

- The architecture doc specifically calls for Base62 with a counter.
- Counter-based codes are short, deterministic, and avoid collision handling complexity.

## Validation Rules

- Accept only `http` and `https` URLs.
- Reject empty strings and malformed URLs with `422`.
- Keep long URLs as submitted after trimming surrounding whitespace.
- Treat exact URL string matches as the idempotency key for now.

Future normalization candidates:

- lower-casing hostnames
- stripping default ports
- removing trailing slash in selected cases

I am intentionally not adding aggressive normalization yet because it can create surprising equivalence rules during an interview build.

## Open Questions for Review

- Should `POST /shorten` always return `200`, or should we distinguish `201` for newly created rows?
- Do we want a public stats endpoint, or should hit counts stay internal for now?
- Should we eventually store per-click events in a separate `url_hits` table if analytics become a requirement?
