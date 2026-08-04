from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import services
from app.auth import require_admin_user, require_current_user
from app.db import get_db
from app.schemas import AuthenticatedUser, GymClassCreate, GymClassDetail

router = APIRouter(prefix="/classes", tags=["classes"])


@router.post("", response_model=GymClassDetail, status_code=201)
def create_class(
    gym_class: GymClassCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_admin_user),
):
    """Create a gym class. Requires an administrator."""
    try:
        return services.create_class(db, gym_class)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{class_id}", response_model=GymClassDetail)
def get_class(
    class_id: str,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_current_user),
):
    """Get a class by ID. Requires authentication."""
    gym_class = services.get_class(db, class_id)
    if not gym_class:
        raise HTTPException(status_code=404, detail="Class not found")
    return gym_class


@router.get("", response_model=List[GymClassDetail])
def list_classes(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_current_user),
):
    """List all classes. Requires authentication."""
    return services.list_classes(db, skip=skip, limit=limit)
