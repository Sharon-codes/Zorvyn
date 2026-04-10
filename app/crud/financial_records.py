from datetime import date
from decimal import Decimal

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models import EntryType, FinancialRecord
from app.schemas import FinancialRecordCreate, FinancialRecordUpdate


def _base_query(db: Session):
    return db.query(FinancialRecord).filter(FinancialRecord.is_deleted.is_(False))


def get(db: Session, record_id: int) -> FinancialRecord | None:
    return _base_query(db).filter(FinancialRecord.id == record_id).first()


def list_filtered(
    db: Session,
    *,
    skip: int,
    limit: int,
    date_from: date | None,
    date_to: date | None,
    category: str | None,
    entry_type: EntryType | None,
) -> tuple[list[FinancialRecord], int]:
    q = _base_query(db)
    if date_from is not None:
        q = q.filter(FinancialRecord.entry_date >= date_from)
    if date_to is not None:
        q = q.filter(FinancialRecord.entry_date <= date_to)
    if category:
        q = q.filter(FinancialRecord.category.ilike(f"%{category.strip()}%"))
    if entry_type is not None:
        q = q.filter(FinancialRecord.entry_type == entry_type)
    q = q.order_by(FinancialRecord.entry_date.desc(), FinancialRecord.id.desc())
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return items, total


def create(db: Session, data: FinancialRecordCreate, created_by_user_id: int | None) -> FinancialRecord:
    rec = FinancialRecord(
        amount=data.amount,
        entry_type=EntryType(data.entry_type.value),
        category=data.category.strip(),
        entry_date=data.entry_date,
        description=data.description,
        created_by_user_id=created_by_user_id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def update(db: Session, record: FinancialRecord, data: FinancialRecordUpdate) -> FinancialRecord:
    if data.amount is not None:
        record.amount = data.amount
    if data.entry_type is not None:
        record.entry_type = EntryType(data.entry_type.value)
    if data.category is not None:
        record.category = data.category.strip()
    if data.entry_date is not None:
        record.entry_date = data.entry_date
    if data.description is not None:
        record.description = data.description
    db.commit()
    db.refresh(record)
    return record


def soft_delete(db: Session, record: FinancialRecord) -> None:
    record.is_deleted = True
    db.commit()


def aggregates_for_range(
    db: Session,
    date_from: date | None,
    date_to: date | None,
) -> tuple[Decimal, Decimal]:
    def filtered_sum(etype: EntryType) -> Decimal:
        q = db.query(func.coalesce(func.sum(FinancialRecord.amount), 0)).filter(
            FinancialRecord.is_deleted.is_(False),
            FinancialRecord.entry_type == etype,
        )
        if date_from is not None:
            q = q.filter(FinancialRecord.entry_date >= date_from)
        if date_to is not None:
            q = q.filter(FinancialRecord.entry_date <= date_to)
        v = q.scalar()
        return Decimal(str(v or 0))

    return filtered_sum(EntryType.income), filtered_sum(EntryType.expense)


def category_totals(
    db: Session,
    date_from: date | None,
    date_to: date | None,
) -> list[tuple[str, Decimal, Decimal]]:
    q = (
        db.query(
            FinancialRecord.category,
            func.sum(
                case((FinancialRecord.entry_type == EntryType.income, FinancialRecord.amount), else_=0)
            ).label("inc"),
            func.sum(
                case((FinancialRecord.entry_type == EntryType.expense, FinancialRecord.amount), else_=0)
            ).label("exp"),
        )
        .filter(FinancialRecord.is_deleted.is_(False))
        .group_by(FinancialRecord.category)
    )
    if date_from is not None:
        q = q.filter(FinancialRecord.entry_date >= date_from)
    if date_to is not None:
        q = q.filter(FinancialRecord.entry_date <= date_to)
    rows = q.all()
    return [(r[0], Decimal(str(r[1] or 0)), Decimal(str(r[2] or 0))) for r in rows]


def recent(db: Session, limit: int, date_from: date | None, date_to: date | None) -> list[FinancialRecord]:
    q = _base_query(db).order_by(FinancialRecord.entry_date.desc(), FinancialRecord.id.desc())
    if date_from is not None:
        q = q.filter(FinancialRecord.entry_date >= date_from)
    if date_to is not None:
        q = q.filter(FinancialRecord.entry_date <= date_to)
    return q.limit(limit).all()


def weekly_trends(
    db: Session,
    date_from: date | None,
    date_to: date | None,
) -> list[tuple[date, Decimal, Decimal]]:
    """SQLite: use strftime for week start Monday as YYYY-WW approximation via date."""
    # Portable approach: group by ISO year-week using entry_date
    q = (
        db.query(
            FinancialRecord.entry_date,
            FinancialRecord.entry_type,
            func.sum(FinancialRecord.amount).label("amt"),
        )
        .filter(FinancialRecord.is_deleted.is_(False))
        .group_by(FinancialRecord.entry_date, FinancialRecord.entry_type)
    )
    if date_from is not None:
        q = q.filter(FinancialRecord.entry_date >= date_from)
    if date_to is not None:
        q = q.filter(FinancialRecord.entry_date <= date_to)
    rows = q.all()
    from collections import defaultdict

    by_week: dict[tuple[int, int], dict[str, Decimal]] = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0)})
    for d, et, amt in rows:
        iso = d.isocalendar()
        key = (iso.year, iso.week)
        by_week[key][et.value] += Decimal(str(amt))
    out: list[tuple[date, Decimal, Decimal]] = []
    for (y, w), vals in sorted(by_week.items()):
        # Monday of ISO week
        try:
            period_start = date.fromisocalendar(y, w, 1)
        except ValueError:
            continue
        inc = vals["income"]
        exp = vals["expense"]
        out.append((period_start, inc, exp))
    return out


def monthly_trends(
    db: Session,
    date_from: date | None,
    date_to: date | None,
) -> list[tuple[date, Decimal, Decimal]]:
    q = (
        db.query(
            func.strftime("%Y-%m", FinancialRecord.entry_date).label("ym"),
            FinancialRecord.entry_type,
            func.sum(FinancialRecord.amount).label("amt"),
        )
        .filter(FinancialRecord.is_deleted.is_(False))
        .group_by("ym", FinancialRecord.entry_type)
    )
    if date_from is not None:
        q = q.filter(FinancialRecord.entry_date >= date_from)
    if date_to is not None:
        q = q.filter(FinancialRecord.entry_date <= date_to)
    rows = q.all()
    from collections import defaultdict

    by_month: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0)})
    for ym, et, amt in rows:
        by_month[ym][et.value] += Decimal(str(amt))
    out: list[tuple[date, Decimal, Decimal]] = []
    for ym in sorted(by_month.keys()):
        y, m = map(int, ym.split("-"))
        period_start = date(y, m, 1)
        vals = by_month[ym]
        out.append((period_start, vals["income"], vals["expense"]))
    return out
