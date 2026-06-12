"""FastAPI app for the URL shortener contract."""

from __future__ import annotations

import os

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import AnyHttpUrl, BaseModel, Field, field_validator

from app.store.base import Link, Store
from app.store.memory import MemoryStore
from app.store.sqlite import SqliteStore

app = FastAPI(
    title="URL Shortener",
    version="0.1.0",
    description="Submit a long URL, get a short code, and resolve it later.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# SQLite is the default backend; set STORE_BACKEND=memory for an ephemeral run,
# or DB_PATH=/some/file.db to relocate the database file.
_store: Store | None = None


def _build_default_store() -> Store:
    if os.getenv("STORE_BACKEND", "sqlite").lower() == "memory":
        return MemoryStore()
    return SqliteStore(os.getenv("DB_PATH", "links.db"))


def get_store() -> Store:
    """Lazily build the default store so importing the app (and tests that
    override this dependency) never create a stray DB file."""
    global _store
    if _store is None:
        _store = _build_default_store()
    return _store


class ShortenRequest(BaseModel):
    url: AnyHttpUrl = Field(
        ...,
        description="Absolute http(s) URL to shorten.",
        json_schema_extra={"example": "https://example.com/some/very/long/path"},
    )

    @field_validator("url", mode="before")
    @classmethod
    def strip_surrounding_whitespace(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class UrlResponse(BaseModel):
    code: str
    short_url: str
    long_url: str
    hit_count: int
    created_at: str
    last_accessed_at: str | None


def _build_short_url(request: Request, code: str) -> str:
    return str(request.base_url).rstrip("/") + f"/{code}"


def _to_response(link: Link, request: Request) -> UrlResponse:
    return UrlResponse(
        code=link.code,
        short_url=_build_short_url(request, link.code),
        long_url=link.long_url,
        hit_count=link.hit_count,
        created_at=link.created_at,
        last_accessed_at=link.last_accessed_at,
    )


@app.get("/health", tags=["meta"], summary="Liveness check")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/shorten",
    response_model=UrlResponse,
    status_code=201,
    tags=["links"],
    summary="Create or reuse a short link",
    responses={
        201: {"description": "A new short link was created for this URL."},
        200: {
            "description": "An existing mapping was reused — submitting the same "
            "URL is idempotent and returns the original code."
        },
        422: {
            "description": "Validation failed: the `url` field is missing, empty, "
            "or not a well-formed absolute http(s) URL."
        },
        500: {
            "description": "The short link could not be persisted due to an "
            "internal storage error."
        },
    },
)
def shorten(
    body: ShortenRequest,
    request: Request,
    response: Response,
    store: Store = Depends(get_store),
) -> UrlResponse:
    """Create a short link for `url`, or return the existing one if the same URL
    was submitted before (idempotent). Returns ``201`` when a new mapping is
    created and ``200`` when an existing one is reused."""
    long_url = str(body.url)
    try:
        existing = store.get_by_long_url(long_url)
        if existing is not None:
            response.status_code = 200
            return _to_response(existing, request)

        created = store.create(long_url)
    except Exception as exc:  # storage failure — surface as 500, never leak a stack trace
        raise HTTPException(
            status_code=500,
            detail=f"failed to persist short link for {long_url!r}: {exc}",
        ) from exc

    response.status_code = 201
    return _to_response(created, request)


@app.get(
    "/urls/{code}",
    response_model=UrlResponse,
    tags=["links"],
    summary="Read stored URL metadata",
)
def get_url(code: str, request: Request, store: Store = Depends(get_store)) -> UrlResponse:
    link = store.get_by_code(code)
    if link is None:
        raise HTTPException(status_code=404, detail="unknown code")
    return _to_response(link, request)


@app.get(
    "/{code}",
    tags=["links"],
    summary="Resolve a short code",
    responses={
        302: {"description": "Redirect to the original URL"},
        404: {"description": "Unknown code"},
    },
)
def resolve(code: str, store: Store = Depends(get_store)) -> RedirectResponse:
    link = store.get_by_code(code)
    if link is None:
        raise HTTPException(status_code=404, detail="unknown code")
    store.increment_hit_count(code)
    return RedirectResponse(url=link.long_url, status_code=302)
