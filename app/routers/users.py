from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud import users as users_crud
from app.database import get_db
from app.dependencies import RequireAdmin
from app.schemas import UserCreate, UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=dict)
def list_users(
    _: RequireAdmin,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    items, total = users_crud.list_users(db, skip=skip, limit=limit)
    return {
        "items": [UserResponse.model_validate(u) for u in items],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(_: RequireAdmin, body: UserCreate, db: Session = Depends(get_db)):
    if users_crud.get_by_email(db, body.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already in use")
    return users_crud.create_user(db, body)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(_: RequireAdmin, user_id: int, db: Session = Depends(get_db)):
    user = users_crud.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(_: RequireAdmin, user_id: int, body: UserUpdate, db: Session = Depends(get_db)):
    user = users_crud.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if body.email is not None:
        existing = users_crud.get_by_email(db, body.email)
        if existing is not None and existing.id != user.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already in use")
    return users_crud.update_user(db, user, body)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(admin: RequireAdmin, user_id: int, db: Session = Depends(get_db)):
    user = users_crud.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete your own account")
    users_crud.delete_user(db, user)
