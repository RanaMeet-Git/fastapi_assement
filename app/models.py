from sqlalchemy import Column, String, Integer, DateTime, CheckConstraint, Text, ForeignKey, Boolean, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    user_id = Column(String(100), primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False, nullable=False)
    hashed_password = Column(String(255), nullable=True)

    # Relationships
    enrollments = relationship("Enrollment", back_populates="user")


class GymClass(Base):
    __tablename__ = "gym_classes"

    class_id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    instructor = Column(String(255), nullable=False)
    scheduled_at = Column(DateTime, nullable=False)
    capacity_total = Column(Integer, nullable=False, default=0)
    capacity_available = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    enrollments = relationship("Enrollment", back_populates="gym_class")

    __table_args__ = (
        CheckConstraint('capacity_available >= 0', name='check_capacity_available_non_negative'),
        CheckConstraint('capacity_total >= 0', name='check_capacity_total_non_negative'),
    )


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(100), ForeignKey('users.user_id'), nullable=False)
    class_id = Column(String(100), ForeignKey('gym_classes.class_id'), nullable=False)
    seats_requested = Column(Integer, nullable=False, default=1)
    idempotency_key = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="enrolled")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="enrollments")
    gym_class = relationship("GymClass", back_populates="enrollments")

    __table_args__ = (
        CheckConstraint('seats_requested > 0', name='check_seats_requested_positive'),
        UniqueConstraint('user_id', 'idempotency_key', name='uq_enrollments_user_idempotency_key'),
    )
