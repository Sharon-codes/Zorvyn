"""
Populate SQLite with a demo admin, analyst, viewer, and sample transactions.
Run from project root: python -m app.seed
"""

from datetime import date, timedelta

from app.database import Base, SessionLocal, engine
from app.models import EntryType, FinancialRecord, User, UserRole
from app.security import hash_password


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == "admin@example.com").first():
            print("Seed already applied (admin@example.com exists). Skipping.")
            return

        users = [
            User(
                email="admin@example.com",
                hashed_password=hash_password("adminpass123"),
                full_name="Admin User",
                role=UserRole.admin,
                is_active=True,
            ),
            User(
                email="analyst@example.com",
                hashed_password=hash_password("analystpass123"),
                full_name="Analyst User",
                role=UserRole.analyst,
                is_active=True,
            ),
            User(
                email="viewer@example.com",
                hashed_password=hash_password("viewerpass123"),
                full_name="Viewer User",
                role=UserRole.viewer,
                is_active=True,
            ),
        ]
        for u in users:
            db.add(u)
        db.flush()

        admin = db.query(User).filter(User.email == "admin@example.com").one()
        today = date.today()
        sample = [
            FinancialRecord(
                amount=5000,
                entry_type=EntryType.income,
                category="Salary",
                entry_date=today - timedelta(days=40),
                description="Monthly salary",
                created_by_user_id=admin.id,
            ),
            FinancialRecord(
                amount=1200,
                entry_type=EntryType.expense,
                category="Rent",
                entry_date=today - timedelta(days=38),
                description="Office rent",
                created_by_user_id=admin.id,
            ),
            FinancialRecord(
                amount=350,
                entry_type=EntryType.expense,
                category="Utilities",
                entry_date=today - timedelta(days=30),
                description="Electricity",
                created_by_user_id=admin.id,
            ),
            FinancialRecord(
                amount=800,
                entry_type=EntryType.income,
                category="Consulting",
                entry_date=today - timedelta(days=14),
                description="Side project",
                created_by_user_id=admin.id,
            ),
            FinancialRecord(
                amount=95.5,
                entry_type=EntryType.expense,
                category="Software",
                entry_date=today - timedelta(days=7),
                description="SaaS subscription",
                created_by_user_id=admin.id,
            ),
        ]
        for r in sample:
            db.add(r)
        db.commit()
        print("Seed complete. Demo logins (password shown for local dev only):")
        print("  admin@example.com / adminpass123")
        print("  analyst@example.com / analystpass123")
        print("  viewer@example.com / viewerpass123")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
