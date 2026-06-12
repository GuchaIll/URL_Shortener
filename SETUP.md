# Python web-service starter — setup (no Docker)

A minimal, reproducible FastAPI + SQLite + pytest stack. Copy this into any new project.

## 1. The stack (and why each piece)

| Dependency | Role | Why this one |
|------------|------|--------------|
| **python 3.11+** | runtime | `X | None` syntax, modern stdlib |
| **fastapi** | web framework | auto-validates via Pydantic, free `/docs` Swagger UI |
| **uvicorn** | ASGI server | runs the FastAPI app over real HTTP |
| **httpx** | HTTP client | the crawler's fetcher; also powers FastAPI's TestClient |
| **beautifulsoup4** | HTML parsing | link/title extraction |
| **pytest** | testing | unit + integration (via TestClient) |

Everything else is **standard library** — no extra installs:
`sqlite3` (DB), `json`, `uuid`, `datetime`, `urllib.parse`, `collections`, `dataclasses`, `typing`.
**No Docker. No Postgres. No ORM.** SQLite is a single file (or `:memory:`).

## 2. Bootstrap a new project (copy-paste)

```bash
mkdir myproject && cd myproject
python3 -m venv .venv            # isolated env — never pip-install globally
source .venv/bin/activate        # prompt now shows (.venv)

pip install fastapi uvicorn httpx beautifulsoup4 pytest
pip freeze > requirements.txt    # pin what you installed

mkdir -p app/store tests
touch app/__init__.py tests/__init__.py
```

Reinstall later (or on another machine):
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Layout that made this testable

```
app/
  api.py        # FastAPI app + endpoints + Pydantic schemas
  <domain>.py   # business logic (crawler, frontier, parser, scope, fetcher)
  store/
    base.py     # Protocol interface + record dataclasses  <- the swap-point
    sqlite.py   # default backend
    memory.py   # test backend (optional)
tests/
  test_*.py     # pytest files
requirements.txt
```

**The one pattern that matters:** in `api.py`, expose dependencies behind functions
(`get_store`, `get_fetcher`) and inject with `Depends(...)`. Tests override them via
`app.dependency_overrides` to swap in an in-memory DB and a fake network client — so the
whole API is testable **with zero real network and zero DB file.**

## 4. Run & test

```bash
source .venv/bin/activate     # do this once per terminal

pytest -q                     # full suite (your verification)
pytest -x -k api              # stop at first failure, only api tests

uvicorn app.api:app --reload  # start server -> http://127.0.0.1:8000
#   then open /docs in a browser to click-test (no curl needed)
```

## 5. Pre-flight (do BEFORE any interview clock starts)
- [ ] `python3 -m venv .venv && source .venv/bin/activate`
- [ ] `pip install -r requirements.txt`
- [ ] `pytest -q` runs (even with 0 tests) — proves the runner works
- [ ] `uvicorn app.api:app` boots and `/docs` loads
- [ ] one trivial test passes — confirms imports + layout are sane
