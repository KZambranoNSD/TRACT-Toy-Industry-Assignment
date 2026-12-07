from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.auth import CurrentFinisherId
from app.db import get_session
from app.scoping import list_toys

router = APIRouter(tags=["toys"])


class ToyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    toy_code: str
    name: str
    retail_price_cents: int
    units_per_year: int


@router.get("/toys")
def get_toys(
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
) -> list[ToyOut]:
    """The caller's toy records, by toy code."""
    return [ToyOut.model_validate(toy) for toy in list_toys(session, finisher_id)]
