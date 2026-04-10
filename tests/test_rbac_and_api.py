from datetime import date

from app.models import EntryType, FinancialRecord, User, UserRole
from app.security import hash_password

from tests.conftest import auth_headers, login_json


def _add_user(db, email: str, role: UserRole, password: str = "password12345") -> User:
    u = User(
        email=email,
        hashed_password=hash_password(password),
        full_name="Test User",
        role=role,
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_viewer_dashboard_ok_records_forbidden(client):
    import app.database as database

    db = database.SessionLocal()
    try:
        _add_user(db, "v@example.com", UserRole.viewer)
        _add_user(db, "a@example.com", UserRole.admin)
        admin = db.query(User).filter(User.email == "a@example.com").one()
        db.add(
            FinancialRecord(
                amount=100,
                entry_type=EntryType.income,
                category="Test",
                entry_date=date.today(),
                created_by_user_id=admin.id,
            )
        )
        db.commit()
    finally:
        db.close()

    vt = login_json(client, "v@example.com", "password12345")
    r = client.get("/dashboard/summary", headers=auth_headers(vt))
    assert r.status_code == 200
    data = r.json()
    assert "total_income" in data
    assert data["recent_activity"]

    r2 = client.get("/records", headers=auth_headers(vt))
    assert r2.status_code == 403


def test_analyst_can_list_records_not_create(client):
    import app.database as database

    db = database.SessionLocal()
    try:
        _add_user(db, "an@example.com", UserRole.analyst)
        _add_user(db, "ad@example.com", UserRole.admin)
        admin = db.query(User).filter(User.email == "ad@example.com").one()
        db.add(
            FinancialRecord(
                amount=50,
                entry_type=EntryType.expense,
                category="X",
                entry_date=date.today(),
                created_by_user_id=admin.id,
            )
        )
        db.commit()
    finally:
        db.close()

    at = login_json(client, "an@example.com", "password12345")
    r = client.get("/records", headers=auth_headers(at))
    assert r.status_code == 200
    assert r.json()["total"] >= 1

    r2 = client.post(
        "/records",
        headers=auth_headers(at),
        json={
            "amount": "10.00",
            "entry_type": "expense",
            "category": "Y",
            "entry_date": str(date.today()),
        },
    )
    assert r2.status_code == 403


def test_admin_crud_and_soft_delete(client):
    import app.database as database

    db = database.SessionLocal()
    try:
        _add_user(db, "admin@example.com", UserRole.admin)
    finally:
        db.close()

    t = login_json(client, "admin@example.com", "password12345")
    h = auth_headers(t)
    r = client.post(
        "/records",
        headers=h,
        json={
            "amount": "25.50",
            "entry_type": "income",
            "category": "Bonus",
            "entry_date": str(date.today()),
            "description": "x",
        },
    )
    assert r.status_code == 201
    rid = r.json()["id"]

    r_del = client.delete(f"/records/{rid}", headers=h)
    assert r_del.status_code == 204

    r_get = client.get(f"/records/{rid}", headers=h)
    assert r_get.status_code == 404


def test_validation_rejects_negative_amount(client):
    import app.database as database

    db = database.SessionLocal()
    try:
        _add_user(db, "admin2@example.com", UserRole.admin)
    finally:
        db.close()

    t = login_json(client, "admin2@example.com", "password12345")
    r = client.post(
        "/records",
        headers=auth_headers(t),
        json={
            "amount": "-1",
            "entry_type": "expense",
            "category": "Bad",
            "entry_date": str(date.today()),
        },
    )
    assert r.status_code == 422
