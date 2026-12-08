from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import CurrentFinisherId
from app.db import get_session
from app.models import RecallStatus
from app.scoping import summarize_exposure

router = APIRouter(tags=["exposure"])


class ExposureSummaryOut(BaseModel):
    affected_toys: int
    total_toys: int
    affected_parts: int  # Distinct parts on the affected toys' paths.
    total_parts: int
    flagged_suppliers: int
    total_suppliers: int  # Suppliers in the caller's chain.
    by_status: dict[RecallStatus, int]  # Affected toys per status; all present.


@router.get("/exposure-summary")
def get_exposure_summary(
    finisher_id: CurrentFinisherId,
    session: Annotated[Session, Depends(get_session)],
) -> ExposureSummaryOut:
    """The caller's exposure in numbers, counted from the affected-toys trace."""
    summary = summarize_exposure(session, finisher_id)
    return ExposureSummaryOut(
        affected_toys=summary.affected_toys,
        total_toys=summary.total_toys,
        affected_parts=summary.affected_parts,
        total_parts=summary.total_parts,
        flagged_suppliers=summary.flagged_suppliers,
        total_suppliers=summary.total_suppliers,
        by_status=summary.by_status,
    )
