"""User management routes under /api/users."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import FreelancerOption, UserRead, UserUpdate

router = APIRouter(prefix="/api/users", tags=["Users (/api/users)"])


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserRead:
    """Return authenticated user profile."""
    return UserRead.model_validate(current_user)


@router.patch("/me", response_model=UserRead)
def update_current_user(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    """Update authenticated user profile."""
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return UserRead.model_validate(current_user)


@router.get("/freelancers", response_model=List[FreelancerOption])
def list_freelancers(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> List[FreelancerOption]:
    """List active freelancer/developer/agency accounts for client project submission."""
    users = (
        db.query(User)
        .filter(User.is_active.is_(True), User.is_available.is_(True), User.role != "client")
        .order_by(User.full_name.asc())
        .all()
    )
    return [FreelancerOption.model_validate(u) for u in users]
