"""A liveness probe that can be called without a login.

The daily check used to lean on an auth route, so a login problem read as a dead
database. This one touches the database and nothing else: a plain SELECT 1 proves
the connection, and no row, count or version ever leaves the app.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from .database import get_db

router = APIRouter(tags=["Health"])


@router.get("/ping")
def ping(db: Session = Depends(get_db)):
    """Answers {"ok": true} once the database has answered a query."""
    db.execute(text("select 1"))
    return {"ok": True}
