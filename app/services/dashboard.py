from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app import crud
from app.schemas import CategoryTotal, DashboardSummary, RecentActivityItem, TrendPoint


def build_dashboard_summary(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    recent_limit: int = 10,
) -> DashboardSummary:
    total_income, total_expense = crud.financial_records.aggregates_for_range(db, date_from, date_to)
    net = total_income - total_expense

    cat_rows = crud.financial_records.category_totals(db, date_from, date_to)
    category_totals = [
        CategoryTotal(
            category=c,
            total_income=inc,
            total_expense=exp,
            net=inc - exp,
        )
        for c, inc, exp in sorted(cat_rows, key=lambda x: x[0])
    ]

    recent_recs = crud.financial_records.recent(db, recent_limit, date_from, date_to)
    recent_activity = [
        RecentActivityItem(
            id=r.id,
            amount=Decimal(str(r.amount)),
            entry_type=r.entry_type,
            category=r.category,
            entry_date=r.entry_date,
            description=r.description,
        )
        for r in recent_recs
    ]

    weekly = crud.financial_records.weekly_trends(db, date_from, date_to)
    weekly_trends = [
        TrendPoint(
            period_start=p,
            label=f"{p.isocalendar().year}-W{p.isocalendar().week:02d}",
            income=inc,
            expense=exp,
            net=inc - exp,
        )
        for p, inc, exp in weekly
    ]

    monthly = crud.financial_records.monthly_trends(db, date_from, date_to)
    monthly_trends = [
        TrendPoint(
            period_start=p,
            label=f"{p.year}-{p.month:02d}",
            income=inc,
            expense=exp,
            net=inc - exp,
        )
        for p, inc, exp in monthly
    ]

    return DashboardSummary(
        total_income=total_income,
        total_expense=total_expense,
        net_balance=net,
        category_totals=category_totals,
        recent_activity=recent_activity,
        weekly_trends=weekly_trends,
        monthly_trends=monthly_trends,
    )
