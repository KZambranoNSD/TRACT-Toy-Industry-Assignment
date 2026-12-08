from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.suppliers import FlagOut, flag_out
from app.auth import CurrentFinisherId, get_current_user
from app.db import get_session
from app.models import RecallStatus, User
from app.scoping import (
    AffectedPath,
    AffectedToy,
    list_affected_toys,
    set_toy_status,
)

router = APIRouter(tags=["affected toys"])


class PathPartOut(BaseModel):
    part_id: str
    name: str
    quantity: int  # Of this part per toy.


class PathFactoryOut(BaseModel):
    factory_id: str
    name: str
    city: str | None  # NULL when missing in the source data (Q3).
    country: str


class FlaggedSupplierOut(BaseModel):
    supplier_id: str
    name: str
    hq_country: str
    flag: FlagOut  # The caller's own flag.


class AlternativeOut(BaseModel):
    """Another supplier of the same part that the caller has not flagged."""

    supplier_id: str
    name: str


class AffectedPathOut(BaseModel):
    part: PathPartOut
    factory: PathFactoryOut
    supplier: FlaggedSupplierOut
    alternatives: list[AlternativeOut]


class AffectedToyOut(BaseModel):
    id: int
    toy_code: str
    name: str
    paths: list[AffectedPathOut]  # By part ID, then factory ID.
    status: RecallStatus  # orders_halted until the caller sets another.
    status_updated_at: datetime | None  # UTC; null until a status is set.
    status_updated_by: str | None


class StatusIn(BaseModel):
    status: RecallStatus


class StatusOut(BaseModel):
    status: RecallStatus
    updated_at: datetime  # UTC, with the offset.
    updated_by: str


def _utc(value: datetime) -> datetime:
    # SQLite drops the offset on storage; the value was written as UTC.
    return value.replace(tzinfo=UTC)


def _path_out(path: AffectedPath) -> AffectedPathOut:
    return AffectedPathOut(
        part=PathPartOut(
            part_id=path.part.part_id, name=path.part.name, quantity=path.quantity
        ),
        factory=PathFactoryOut(
            factory_id=path.factory.factory_id,
            name=path.factory.name,
            city=path.factory.city,
            country=path.factory.country,
        ),
        supplier=FlaggedSupplierOut(
            supplier_id=path.supplier.supplier_id,
            name=path.supplier.name,
            hq_country=path.supplier.hq_country,
            flag=flag_out(path.flag),
        ),
        alternatives=[
            AlternativeOut(supplier_id=s.supplier_id, name=s.name)
            for s in path.alternatives
        ],
    )


def _toy_out(affected: AffectedToy) -> AffectedToyOut:
    row = affected.status
    return AffectedToyOut(
        id=affected.toy.id,
        toy_code=affected.toy.toy_code,
        name=affected.toy.name,
        paths=[_path_out(path) for path in affected.paths],
        status=row.status if row else RecallStatus.ORDERS_HALTED,
        status_updated_at=_utc(row.updated_at) if row else None,
        status_updated_by=row.updated_by if row else None,
    )


@router.get("/affected-toys")
def get_affected_toys(
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
) -> list[AffectedToyOut]:
    """The caller's toys that reach a supplier it flagged, with every path.

    Only the caller's own flags and toys count. Empty when nothing is flagged.
    """
    return [_toy_out(affected) for affected in list_affected_toys(session, finisher_id)]


@router.put("/affected-toys/{toy_id}/status")
def put_toy_status(
    toy_id: int,
    body: StatusIn,
    finisher_id: CurrentFinisherId,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> StatusOut:
    """Set an affected toy's recall status; any status may follow any other.

    404 for a toy that is not the caller's and for one not affected alike.
    """
    row = set_toy_status(session, finisher_id, toy_id, body.status, user.email)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Toy not found"
        )
    return StatusOut(
        status=row.status, updated_at=_utc(row.updated_at), updated_by=row.updated_by
    )
