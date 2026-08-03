"""Business rules and transactional database operations."""
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Enrollment, GymClass, User
from app.schemas import GymClassCreate, UserCreate


class IdempotencyConflictError(ValueError):
    """A client reused a key for a different booking request."""


def create_user(db: Session, user_data: UserCreate) -> User:
    existing_user = db.query(User).filter(User.user_id == user_data.user_id).first()
    if existing_user:
        raise ValueError(f"User with ID {user_data.user_id} already exists")
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise ValueError(f"User with email {user_data.email} already exists")
    user = User(
        user_id=user_data.user_id, email=user_data.email,
        full_name=user_data.full_name, phone=user_data.phone, is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user(db: Session, user_id: str) -> User:
    return db.query(User).filter(User.user_id == user_id).first()


def list_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(User).offset(skip).limit(limit).all()


def create_class(db: Session, class_data: GymClassCreate) -> GymClass:
    existing = db.query(GymClass).filter(GymClass.class_id == class_data.class_id).first()
    if existing:
        raise ValueError(f"Class with ID {class_data.class_id} already exists")
    gym_class = GymClass(
        class_id=class_data.class_id, name=class_data.name,
        instructor=class_data.instructor, scheduled_at=class_data.scheduled_at,
        capacity_total=class_data.capacity_total,
        capacity_available=class_data.capacity_total,
    )
    db.add(gym_class)
    db.commit()
    db.refresh(gym_class)
    return gym_class


def get_class(db: Session, class_id: str) -> GymClass:
    return db.query(GymClass).filter(GymClass.class_id == class_id).first()


def list_classes(db: Session, skip: int = 0, limit: int = 100):
    return db.query(GymClass).offset(skip).limit(limit).all()


def _existing_idempotent_enrollment(db: Session, user_id: str, idempotency_key: str):
    if not idempotency_key:
        return None
    return db.query(Enrollment).filter(
        Enrollment.user_id == user_id,
        Enrollment.idempotency_key == idempotency_key,
    ).first()


def _assert_matching_idempotency_request(
    existing: Enrollment, class_id: str, seats_requested: int,
) -> None:
    """A retry must be identical to the original request for that key."""
    if existing.class_id != class_id or existing.seats_requested != seats_requested:
        raise IdempotencyConflictError(
            "Idempotency key was already used with different booking details"
        )


def create_enrollment(
    db: Session, user_id: str, class_id: str, seats_requested: int,
    idempotency_key: str | None = None,
) -> Enrollment:
    """Create one enrollment, safely handling retries and concurrent bookings."""
    existing = _existing_idempotent_enrollment(db, user_id, idempotency_key)
    if existing:
        _assert_matching_idempotency_request(existing, class_id, seats_requested)
        return existing

    try:
        # This lock makes the capacity validation and decrement atomic.
        gym_class = db.query(GymClass).filter(
            GymClass.class_id == class_id
        ).with_for_update().first()
        if not gym_class:
            raise ValueError(f"Class {class_id} not found")

        existing = _existing_idempotent_enrollment(db, user_id, idempotency_key)
        if existing:
            _assert_matching_idempotency_request(existing, class_id, seats_requested)
            return existing
        if gym_class.capacity_available < seats_requested:
            raise ValueError(f"Not enough capacity available for {class_id}")

        gym_class.capacity_available -= seats_requested
        enrollment = Enrollment(
            id=str(uuid.uuid4()), user_id=user_id, class_id=class_id,
            seats_requested=seats_requested, idempotency_key=idempotency_key,
            status="enrolled",
        )
        db.add(enrollment)
        db.commit()
        db.refresh(enrollment)
        return enrollment
    except IntegrityError:
        # The database unique constraint protects retries across workers/classes.
        db.rollback()
        existing = _existing_idempotent_enrollment(db, user_id, idempotency_key)
        if existing:
            _assert_matching_idempotency_request(existing, class_id, seats_requested)
            return existing
        raise
    except Exception:
        db.rollback()
        raise


def get_enrollments_by_user(db: Session, user_id: str):
    return db.query(Enrollment).filter(Enrollment.user_id == user_id).all()


def get_enrollment_by_id(db: Session, enrollment_id: str) -> Enrollment:
    return db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()


def cancel_enrollment(db: Session, enrollment_id: str) -> Enrollment:
    """Cancel an active enrollment and atomically return its seats."""
    try:
        # Lock the enrollment before reading its status. This serializes two
        # cancellation requests for the same booking and prevents double seat
        # restoration.
        enrollment = db.query(Enrollment).filter(
            Enrollment.id == enrollment_id
        ).with_for_update().first()
        if not enrollment:
            raise ValueError(f"Enrollment {enrollment_id} not found")
        if enrollment.status == "cancelled":
            raise ValueError(f"Enrollment {enrollment_id} was already cancelled")

        gym_class = db.query(GymClass).filter(
            GymClass.class_id == enrollment.class_id
        ).with_for_update().first()
        if not gym_class:
            raise ValueError(f"Class {enrollment.class_id} not found")
        gym_class.capacity_available += enrollment.seats_requested
        enrollment.status = "cancelled"
        db.commit()
        db.refresh(enrollment)
        return enrollment
    except Exception:
        db.rollback()
        raise
