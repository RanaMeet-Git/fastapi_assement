from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    user_id: str = Field(..., min_length=3, max_length=100, pattern=r'^[A-Z]+-\d+$')
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "MEMBER-001",
                "email": "member@example.com",
                "full_name": "Neha Kapoor",
                "phone": "+91-9876543210"
            }
        }


class UserResponse(BaseModel):
    user_id: str
    email: str
    full_name: str
    phone: Optional[str]
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class UserDetail(BaseModel):
    user_id: str
    email: str
    full_name: str
    phone: Optional[str]
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class GymClassCreate(BaseModel):
    class_id: str = Field(..., min_length=3, max_length=100, pattern=r'^[A-Z]+-\d+$')
    name: str = Field(..., min_length=1, max_length=255)
    instructor: str = Field(..., min_length=1, max_length=255)
    scheduled_at: datetime
    capacity_total: int = Field(..., gt=0, le=1000)

    class Config:
        json_schema_extra = {
            "example": {
                "class_id": "CLASS-001",
                "name": "Sunrise Yoga",
                "instructor": "Meera Nair",
                "scheduled_at": "2026-08-05T06:30:00",
                "capacity_total": 20
            }
        }


class GymClassDetail(BaseModel):
    class_id: str
    name: str
    instructor: str
    scheduled_at: datetime
    capacity_total: int
    capacity_available: int
    created_at: datetime

    class Config:
        from_attributes = True


class EnrollmentCreate(BaseModel):
    user_id: str = Field(..., min_length=3, max_length=100)
    class_id: str = Field(..., min_length=3, max_length=100)
    seats_requested: int = Field(default=1, gt=0, le=5, description="Member + any guest spots")
    idempotency_key: Optional[str] = Field(None, max_length=255)

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "MEMBER-001",
                "class_id": "CLASS-001",
                "seats_requested": 1,
                "idempotency_key": "enrollment-abc-123"
            }
        }


class EnrollmentResponse(BaseModel):
    enrollment_id: str
    status: str

    class Config:
        from_attributes = True


class EnrollmentDetail(BaseModel):
    id: str
    user_id: str
    class_id: str
    seats_requested: int
    status: str
    idempotency_key: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuthenticatedUser(BaseModel):
    user_id: str
    username: str


# Auth schemas
class SignupRequest(BaseModel):
    user_id: str = Field(..., min_length=3, max_length=100, pattern=r'^[A-Z]+-\d+$')
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "MEMBER-001",
                "email": "member@example.com",
                "full_name": "Neha Kapoor",
                "phone": "+91-9876543210",
                "password": "securepassword123"
            }
        }


class SigninRequest(BaseModel):
    user_id: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "MEMBER-001",
                "password": "securepassword123"
            }
        }


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str


class AuthUserDetail(BaseModel):
    user_id: str
    email: str
    full_name: str
    phone: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True
