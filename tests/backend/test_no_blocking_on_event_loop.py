"""An `async def` endpoint runs on the server's one event loop. If it also takes the database session (`Db`), its
queries block that loop: with SQLite, waiting for a write lock that another request (in a worker thread) can only
release once the loop sends its response, the whole API froze for good (found 2026-11-30: the progress-photo upload
froze the e2e server mid-run, the long-standing "parallel-load flakiness"). Endpoints with the database are plain `def`
(FastAPI runs them in a worker thread); an async one must hand its database work to a thread itself."""

import inspect

from app.db import get_db
from app.main import app


def _routes(routes):
    """Every endpoint, including those inside included routers (newer FastAPI keeps them nested)."""
    for r in routes:
        inner = getattr(r, "original_router", None)
        if inner is not None:
            yield from _routes(inner.routes)
        elif getattr(r, "dependant", None) is not None:
            yield r


def _uses_db(dependant) -> bool:
    """The endpoint itself takes the session (not a dependency that runs in its own thread, like the login check)."""
    return any(d.call is get_db for d in dependant.dependencies)


def test_no_async_endpoint_uses_the_database_on_the_event_loop():
    offenders = [f"{', '.join(sorted(r.methods))} {r.path} ({r.endpoint.__name__})" for r in _routes(app.routes)
                 if inspect.iscoroutinefunction(r.endpoint) and _uses_db(r.dependant)]
    assert not offenders, "async endpoints that take Db (make them def, or run the database work in a thread): " + "; ".join(offenders)


def test_the_check_finds_the_database_session():
    """The check itself works: plenty of plain endpoints take Db."""
    assert sum(1 for r in _routes(app.routes) if _uses_db(r.dependant)) > 20
