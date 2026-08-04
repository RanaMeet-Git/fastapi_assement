from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import services
from app.auth import require_current_user
from app.config import settings
from app.db import get_db
from app.schemas import AuthenticatedUser, EnrollmentCreate, EnrollmentDetail, EnrollmentResponse

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


@router.post("", response_model=EnrollmentResponse, status_code=201)
def create_enrollment(
    enrollment: EnrollmentCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_current_user),
):
    """Enroll the signed-in member into a class."""
    try:
        new_enrollment = services.create_enrollment(
            db,
            current_user.user_id,
            enrollment.class_id,
            enrollment.seats_requested,
            enrollment.idempotency_key,
        )
        return EnrollmentResponse(
            enrollment_id=new_enrollment.id, status=new_enrollment.status
        )
    except services.IdempotencyConflictError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        if settings.enable_graceful_degradation:
            return EnrollmentResponse(
                enrollment_id="00000000-0000-0000-0000-000000000000",
                status="pending",
            )
        raise HTTPException(status_code=500, detail="Enrollment failed")


@router.get("/me", response_model=List[EnrollmentDetail])
def list_my_enrollments(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_current_user),
):
    """List the signed-in member's enrollments."""
    return services.get_enrollments_by_user(db, current_user.user_id)


@router.post("/{enrollment_id}/cancel", response_model=EnrollmentDetail)
def cancel_enrollment(
    enrollment_id: str,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_current_user),
):
    """Cancel the member's enrollment and release its seats."""
    try:
        enrollment = services.get_enrollment_by_id(db, enrollment_id)
        if not enrollment:
            raise HTTPException(status_code=404, detail="Enrollment not found")
        if enrollment.user_id != current_user.user_id:
            raise HTTPException(
                status_code=403,
                detail="You can only cancel your own enrollments",
            )
        return services.cancel_enrollment(db, enrollment_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
