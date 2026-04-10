from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import EntryType, UserRole


class RoleEnum(str, Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"


class EntryTypeEnum(str, Enum):
    income = "income"
    expense = "expense"


# --- Auth ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str | None = None
    role: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RegisterRequest(BaseModel):
    """Public sign-up always creates a viewer; admins assign other roles via POST /users."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


# --- Users ---
class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=255)
    role: RoleEnum
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: RoleEnum | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


# --- Financial records ---
class FinancialRecordBase(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2, max_digits=14)
    entry_type: EntryTypeEnum
    category: str = Field(min_length=1, max_length=128)
    entry_date: date
    description: str | None = Field(default=None, max_length=4000)

    @field_validator("category")
    @classmethod
    def strip_category(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("category cannot be blank")
        return s


class FinancialRecordCreate(FinancialRecordBase):
    pass


class FinancialRecordUpdate(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0, decimal_places=2, max_digits=14)
    entry_type: EntryTypeEnum | None = None
    category: str | None = Field(default=None, min_length=1, max_length=128)
    entry_date: date | None = None
    description: str | None = Field(default=None, max_length=4000)


class FinancialRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: Decimal
    entry_type: EntryType
    category: str
    entry_date: date
    description: str | None
    created_at: datetime
    updated_at: datetime | None
    created_by_user_id: int | None


class FinancialRecordListResponse(BaseModel):
    items: list[FinancialRecordResponse]
    total: int
    skip: int
    limit: int


# --- Dashboard ---
class CategoryTotal(BaseModel):
    category: str
    total_income: Decimal
    total_expense: Decimal
    net: Decimal


class TrendPoint(BaseModel):
    period_start: date
    label: str
    income: Decimal
    expense: Decimal
    net: Decimal


class RecentActivityItem(BaseModel):
    id: int
    amount: Decimal
    entry_type: EntryType
    category: str
    entry_date: date
    description: str | None


class DashboardSummary(BaseModel):
    total_income: Decimal
    total_expense: Decimal
    net_balance: Decimal
    category_totals: list[CategoryTotal]
    recent_activity: list[RecentActivityItem]
    weekly_trends: list[TrendPoint]
    monthly_trends: list[TrendPoint]
