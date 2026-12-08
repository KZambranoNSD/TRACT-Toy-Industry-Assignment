from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import CurrentFinisherId, get_current_user
from app.db import get_session
from app.models import NOTE_MAX_LENGTH, SupplierFlag, User
from app.scoping import flag_supplier, list_suppliers, unflag_supplier

router = APIRouter(tags=["suppliers"])


class FlagIn(BaseModel):
    note: str | None = Field(default=None, max_length=NOTE_MAX_LENGTH)


class FlagOut(BaseModel):
    flagged_at: datetime  # UTC, with the offset.
    flagged_by: str
    note: str | None


def flag_out(flag: SupplierFlag | None) -> FlagOut | None:
    """The caller's flag for output, or None when unflagged."""
    return _flag_out(flag) if flag is not None else None


def _flag_out(flag: SupplierFlag) -> FlagOut:
    return FlagOut(
        # SQLite drops the offset on storage; the value was written as UTC.
        flagged_at=flag.flagged_at.replace(tzinfo=UTC),
        flagged_by=flag.flagged_by,
        note=flag.note,
    )


class SupplierOut(BaseModel):
    supplier_id: str
    name: str
    hq_country: str
    in_my_chain: bool  # Only ever about the caller's own toys.
    flag: FlagOut | None  # Only ever the caller's own flag.


@router.get("/suppliers")
def get_suppliers(
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
    include_all: Annotated[
        bool,
        Query(
            alias="all",
            description="View all: include suppliers outside your toys' chain.",
        ),
    ] = False,
) -> list[SupplierOut]:
    """Suppliers in the caller's chain; with all=true, every supplier."""
    return [
        SupplierOut(
            supplier_id=row.supplier.supplier_id,
            name=row.supplier.name,
            hq_country=row.supplier.hq_country,
            in_my_chain=row.in_my_chain,
            flag=flag_out(row.flag),
        )
        for row in list_suppliers(session, finisher_id, include_all=include_all)
    ]


@router.put("/suppliers/{supplier_id}/flag")
def put_supplier_flag(
    supplier_id: str,
    body: FlagIn,
    finisher_id: CurrentFinisherId,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> FlagOut:
    """Flag a supplier in the caller's chain as using child labor.

    Idempotent: flagging again returns the first flag unchanged. 404 for an
    unknown supplier and for one outside the caller's chain alike.
    """
    note = body.note.strip() if body.note else None
    flag = flag_supplier(session, finisher_id, supplier_id, user.email, note or None)
    if flag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found"
        )
    return _flag_out(flag)


@router.delete("/suppliers/{supplier_id}/flag", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier_flag(
    supplier_id: str,
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
) -> None:
    """Unflag a supplier; toys no longer affected lose their recall status.

    404 when the caller has no flag on it: an unknown supplier, one outside
    the chain and one only another Finisher flagged look the same.
    """
    if not unflag_supplier(session, finisher_id, supplier_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Flag not found"
        )
