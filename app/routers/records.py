from datetime import date
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud import financial_records as records_crud
from app.database import get_db
from app.dependencies import RequireAdmin, RequireAnalyst
from app.models import EntryType
from app.schemas import (
    FinancialRecordCreate,
    FinancialRecordListResponse,
    FinancialRecordResponse,
    FinancialRecordUpdate,
)

router = APIRouter(prefix="/records", tags=["financial-records"])


class EntryTypeQuery(str, Enum):
    income = "income"
    expense = "expense"


@router.get("", response_model=FinancialRecordListResponse)
def list_records(
    _: RequireAnalyst,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    category: str | None = Query(None, max_length=128),
    entry_type: EntryTypeQuery | None = None,
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from must be on or before date_to",
        )
    et = EntryType(entry_type.value) if entry_type else None
    items, total = records_crud.list_filtered(
        db,
        skip=skip,
        limit=limit,
        date_from=date_from,
        date_to=date_to,
        category=category,
        entry_type=et,
    )
    return FinancialRecordListResponse(
        items=[FinancialRecordResponse.model_validate(r) for r in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{record_id}", response_model=FinancialRecordResponse)
def get_record(_: RequireAnalyst, record_id: int, db: Session = Depends(get_db)):
    rec = records_crud.get(db, record_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return rec


@router.post("", response_model=FinancialRecordResponse, status_code=status.HTTP_201_CREATED)
def create_record(admin: RequireAdmin, body: FinancialRecordCreate, db: Session = Depends(get_db)):
    return records_crud.create(db, body, created_by_user_id=admin.id)


@router.patch("/{record_id}", response_model=FinancialRecordResponse)
def update_record(_: RequireAdmin, record_id: int, body: FinancialRecordUpdate, db: Session = Depends(get_db)):
    rec = records_crud.get(db, record_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if not body.model_dump(exclude_unset=True):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No fields to update")
    return records_crud.update(db, rec, body)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(_: RequireAdmin, record_id: int, db: Session = Depends(get_db)):
    rec = records_crud.get(db, record_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    records_crud.soft_delete(db, rec)
