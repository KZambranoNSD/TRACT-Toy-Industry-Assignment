from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import CurrentFinisherId
from app.db import get_session
from app.models import PartSource, Toy
from app.scoping import get_toy_chain, list_toys

router = APIRouter(tags=["toys"])


class ToyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    toy_code: str
    name: str
    retail_price_cents: int
    units_per_year: int


class FactoryOut(BaseModel):
    factory_id: str
    name: str
    city: str | None  # NULL when missing in the source data (Q3).
    country: str


class SupplierRefOut(BaseModel):
    supplier_id: str
    name: str
    hq_country: str


class SourceOut(BaseModel):
    unit_cost_cents: int
    factory: FactoryOut
    supplier: SupplierRefOut


class PartOut(BaseModel):
    part_id: str
    name: str
    quantity: int
    sources: list[SourceOut]  # Two for a dual-sourced part (Q2).


class ToyDetailOut(ToyOut):
    parts: list[PartOut]


def _source_out(source: PartSource) -> SourceOut:
    factory, supplier = source.factory, source.factory.supplier
    return SourceOut(
        unit_cost_cents=source.unit_cost_cents,
        factory=FactoryOut(
            factory_id=factory.factory_id,
            name=factory.name,
            city=factory.city,
            country=factory.country,
        ),
        supplier=SupplierRefOut(
            supplier_id=supplier.supplier_id,
            name=supplier.name,
            hq_country=supplier.hq_country,
        ),
    )


def _detail_out(toy: Toy) -> ToyDetailOut:
    """The chain as nested output: parts by part_id, sources by factory_id."""
    parts = [
        PartOut(
            part_id=line.part.part_id,
            name=line.part.name,
            quantity=line.quantity,
            sources=[
                _source_out(source)
                for source in sorted(line.part.sources, key=lambda s: s.factory_id)
            ],
        )
        for line in sorted(toy.bom_lines, key=lambda line: line.part_id)
    ]
    return ToyDetailOut(**ToyOut.model_validate(toy).model_dump(), parts=parts)


@router.get("/toys")
def get_toys(
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
) -> list[ToyOut]:
    """The caller's toy records, by toy code."""
    return [ToyOut.model_validate(toy) for toy in list_toys(session, finisher_id)]


@router.get("/toys/{toy_id}")
def get_toy_detail(
    toy_id: int,
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
) -> ToyDetailOut:
    """One of the caller's toys with its full chain.

    404 for an unknown id and for another Finisher's toy alike.
    """
    toy = get_toy_chain(session, finisher_id, toy_id)
    if toy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Toy not found"
        )
    return _detail_out(toy)
