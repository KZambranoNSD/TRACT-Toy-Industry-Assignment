from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.suppliers import FlagOut, flag_out
from app.auth import CurrentFinisherId
from app.db import get_session
from app.scoping import AffectedPath, AffectedToy, list_affected_toys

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
    return AffectedToyOut(
        id=affected.toy.id,
        toy_code=affected.toy.toy_code,
        name=affected.toy.name,
        paths=[_path_out(path) for path in affected.paths],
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
