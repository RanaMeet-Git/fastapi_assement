from sqlalchemy.orm import Session
from app.models import User, GymClass, Enrollment
from app.schemas import UserCreate, GymClassCreate
from app.config import settings
from datetime import datetime
import uuid


def create_user(db: Session, user_data: UserCreate) -> User:
    """Register a new member."""
    existing_user = db.query(User).filter(User.user_id == user_data.user_id).first()
    if existing_user:
        raise ValueError(f"User with ID {user_data.user_id} already exists")

    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise ValueError(f"User with email {user_data.email} already exists")

    user = User(
        user_id=user_data.user_id,
        email=user_data.email,
        full_name=user_data.full_name,
        phone=user_data.phone,
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_user(db: Session, user_id: str) -> User:
    """Get member by ID."""
    return db.query(User).filter(User.user_id == user_id).first()


def list_users(db: Session, skip: int = 0, limit: int = 100):
    """List all members."""
    return db.query(User).offset(skip).limit(limit).all()


def create_class(db: Session, class_data: GymClassCreate) -> GymClass:
    """Schedule a new class with a fixed roster capacity."""
    existing = db.query(GymClass).filter(GymClass.class_id == class_data.class_id).first()
    if existing:
        raise ValueError(f"Class with ID {class_data.class_id} already exists")

    gym_class = GymClass(
        class_id=class_data.class_id,
        name=class_data.name,
        instructor=class_data.instructor,
        scheduled_at=class_data.scheduled_at,
        capacity_total=class_data.capacity_total,
        capacity_available=class_data.capacity_total,
    )

    db.add(gym_class)
    db.commit()
    db.refresh(gym_class)

    return gym_class


def get_class(db: Session, class_id: str) -> GymClass:
    """Get a class by ID."""
    return db.query(GymClass).filter(GymClass.class_id == class_id).first()


def list_classes(db: Session, skip: int = 0, limit: int = 100):
    """List all classes."""
    return db.query(GymClass).offset(skip).limit(limit).all()


def create_enrollment(db: Session, user_id: str, class_id: str, seats_requested: int,
                       idempotency_key: str = None) -> Enrollment:
    """
    Enroll a member (and any guests) into a class with idempotency support.

    Uses SELECT FOR UPDATE to lock the gym_class row, preventing race
    conditions where concurrent requests could overbook the class.
    """
    if idempotency_key:
        existing = db.query(Enrollment).filter(
            Enrollment.idempotency_key == idempotency_key
        ).first()
        if existing:
            return existing

    # Pessimistic lock on the class row to prevent concurrent overbooking.
    # Without this lock, two concurrent requests could both read the same
    # capacity_available, both pass the check, and both decrement — leading
    # to capacity_available going negative (or worse, silent overbooking
    # if the constraint didn't exist).
    gym_class = db.query(GymClass).filter(
        GymClass.class_id == class_id
    ).with_for_update().first()
    if not gym_class:
        raise ValueError(f"Class {class_id} not found")

    if gym_class.capacity_available < seats_requested:
        raise ValueError(f"Not enough capacity available for {class_id}")

    # Atomic decrement on the locked row
    gym_class.capacity_available = gym_class.capacity_available - seats_requested

    enrollment = Enrollment(
        id=str(uuid.uuid4()),
        user_id=user_id,
        class_id=class_id,
        seats_requested=seats_requested,
        idempotency_key=idempotency_key,
        status="enrolled",
    )

    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)

    return enrollment


def get_enrollments_by_user(db: Session, user_id: str):
    """Retrieve all enrollments for a member."""
    return db.query(Enrollment).filter(Enrollment.user_id == user_id).all()


def get_enrollment_by_id(db: Session, enrollment_id: str) -> Enrollment:
    """Get a single enrollment by its ID."""
    return db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()


def cancel_enrollment(db: Session, enrollment_id: str) -> Enrollment:
    """
    Cancel an enrollment and release its seats back to the class roster.

    Uses SELECT FOR UPDATE on the gym_class row to prevent race conditions
    where two concurrent cancellations could cause lost updates to the
    capacity_available counter.
    """
    enrollment = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
    if not enrollment:
        raise ValueError(f"Enrollment {enrollment_id} not found")
    if enrollment.status == "cancelled":
        raise ValueError(f"Enrollment {enrollment_id} was already cancelled")

    # Lock the class row to prevent lost updates on capacity_available
    gym_class = db.query(GymClass).filter(
        GymClass.class_id == enrollment.class_id
    ).with_for_update().first()

    # Atomic increment on the locked row
    gym_class.capacity_available = gym_class.capacity_available + enrollment.seats_requested
    enrollment.status = "cancelled"

    db.commit()
    db.refresh(enrollment)

    return enrollment
