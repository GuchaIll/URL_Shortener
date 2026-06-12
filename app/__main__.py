"""Server entry point: `python -m app` (or `python -m app --reload` via env).

Equivalent to `uvicorn app.api:app`, but self-contained so the service has one
canonical launch command. Host/port/reload are env-configurable.
"""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    uvicorn.run(
        "app.api:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
    )


if __name__ == "__main__":
    main()
