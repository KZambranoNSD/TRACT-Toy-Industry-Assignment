"""Every query that touches Finisher data, each scoped by a required finisher_id.

Routes get the finisher_id only from the CurrentFinisherId dependency and read
Finisher data only through these functions (specs/2026-12-07-isolation).
A record outside the caller's scope is returned as None, never as an error
that would reveal it exists; routes turn None into a 404.
"""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Toy


def list_toys(session: Session, finisher_id: str) -> Sequence[Toy]:
    """The Finisher's own toy records, by toy code."""
    return session.scalars(
        select(Toy).where(Toy.finisher_id == finisher_id).order_by(Toy.toy_code)
    ).all()


def get_toy(session: Session, finisher_id: str, toy_id: int) -> Toy | None:
    """One of the Finisher's toy records, or None if missing or not theirs."""
    return session.scalar(
        select(Toy).where(Toy.id == toy_id, Toy.finisher_id == finisher_id)
    )
