# Finance Dashboard Backend

Backend for a finance dashboard: **users and roles**, **financial records (CRUD + filters)**, **aggregated dashboard APIs**, **JWT auth**, **role-based access control**, **SQLite persistence**, validation, and tests.

## Stack

- Python 3.11+
- FastAPI, Pydantic v2, SQLAlchemy 2.0
- SQLite (file `finance.db` by default)
- JWT access tokens (`python-jose`) and bcrypt password hashing (`bcrypt`)

## Assumptions

1. **Single-tenant org**: All financial records belong to one logical organization (no multi-company separation).
2. **Roles** (stored on each user):
   - **viewer**: May call **dashboard** endpoints only (totals, trends, recent activity). Cannot list or mutate raw records or manage users.
   - **analyst**: May **read** records (list + detail with filters). May use dashboard. Cannot create/update/delete records or manage users.
   - **admin**: Full **CRUD** on records (creates are attributed with `created_by_user_id`), **user management**, dashboard access.
3. **Public registration** (`POST /auth/register`) always creates a **viewer**. Admins assign **analyst** / **admin** via `POST /users`.
4. **Soft delete** for records: `DELETE /records/{id}` sets `is_deleted`; deleted rows are excluded from queries and dashboard aggregates.
5. **JWT** carries `sub` (email) and `role`; each request reloads the user from the DB so **`is_active` and role changes take effect** without a new token (tradeoff: extra DB read vs token staleness).

## Setup

```bash
cd finance-backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
python -m app.seed       # optional demo users + sample data
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API: `http://127.0.0.1:8000`
- OpenAPI: `http://127.0.0.1:8000/docs`

Environment (optional `.env`):

| Variable | Default |
|----------|---------|
| `DATABASE_URL` | `sqlite:///./finance.db` |
| `SECRET_KEY` | dev placeholder — **set in any shared environment** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |

## Demo accounts (after `python -m app.seed`)

| Email | Password | Role |
|-------|----------|------|
| admin@example.com | adminpass123 | admin |
| analyst@example.com | analystpass123 | analyst |
| viewer@example.com | viewerpass123 | viewer |

## API overview

| Method | Path | Who | Description |
|--------|------|-----|-------------|
| POST | `/auth/register` | Public | Register (viewer only) |
| POST | `/auth/login` | Public | JWT access token |
| GET | `/users` | admin | Paginated user list |
| POST | `/users` | admin | Create user (any role) |
| GET/PATCH/DELETE | `/users/{id}` | admin | User CRUD |
| GET | `/records` | admin, analyst | List + filters (`date_from`, `date_to`, `category`, `entry_type`, pagination) |
| GET | `/records/{id}` | admin, analyst | Detail |
| POST/PATCH | `/records` … | admin | Create / update |
| DELETE | `/records/{id}` | admin | Soft delete |
| GET | `/dashboard/summary` | all roles | Totals, category breakdown, recent activity, weekly + monthly trends |

## Tests

```bash
pytest -q
```

Tests swap in an in-memory SQLite database via `monkeypatch` so your dev `finance.db` is untouched.

## Tradeoffs

- SQLite keeps the assignment easy to run locally; production would use PostgreSQL and migrations (e.g. Alembic).
- Aggregations use SQL + a small amount of Python for ISO week bucketing; a data warehouse or materialized views would scale further.
- Rate limiting and refresh tokens are not implemented (optional enhancements).
