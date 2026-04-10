from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequireViewerOrAbove
from app.services.dashboard import build_dashboard_summary
from app.schemas import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    _: RequireViewerOrAbove,
    db: Session = Depends(get_db),
    date_from: date | None = None,
    date_to: date | None = None,
    recent_limit: int = Query(10, ge=1, le=50),
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from must be on or before date_to",
        )
    return build_dashboard_summary(db, date_from=date_from, date_to=date_to, recent_limit=recent_limit)
