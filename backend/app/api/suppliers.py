from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import CurrentFinisherId
from app.db import get_session
from app.scoping import list_suppliers

router = APIRouter(tags=["suppliers"])


class SupplierOut(BaseModel):
    supplier_id: str
    name: str
    hq_country: str
    in_my_chain: bool  # Only ever about the caller's own toys.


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
        )
        for row in list_suppliers(session, finisher_id, include_all=include_all)
    ]
