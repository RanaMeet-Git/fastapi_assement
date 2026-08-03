# Gym Class Booking API - Technical Documentation

## Project Overview

A FastAPI backend for gym class enrollment: members register, classes are
scheduled with a fixed roster capacity, and members enroll (with optional
guest spots) or cancel.

### Tech Stack
FastAPI 0.109.0, PostgreSQL 16, SQLAlchemy 2.0.25, Pydantic v2, Uvicorn,
Python 3.11+.

## Architecture

```
gym-class-api/
├── app/
│   ├── main.py                   # App entry point, router registration
│   ├── config.py                 # Environment configuration
│   ├── db.py                      # DB connection/session management
│   ├── models.py                  # SQLAlchemy models (User, GymClass, Enrollment)
│   ├── schemas.py                 # Pydantic request/response models
│   ├── services.py                # Business logic layer
│   ├── routes_users.py            # Member endpoints
│   ├── routes_classes.py          # Class endpoints
│   ├── routes_enrollments.py      # Enroll / cancel endpoints
│   └── auth.py                    # Authentication framework (extensible)
```

```
API Layer (routes_*.py) → Business Logic (services.py) → ORM (models.py) → PostgreSQL
```

## Database Schema

### `users`
user_id (PK), email (unique), full_name, phone, created_at, is_active,
is_admin, hashed_password

### `gym_classes`
class_id (PK), name, instructor, scheduled_at, capacity_total (CHECK >= 0),
capacity_available (CHECK >= 0), created_at

### `enrollments`
id (PK, UUID string), user_id (FK), class_id (FK), seats_requested
(CHECK > 0, member + guests), idempotency_key (unique per user when present), status (`enrolled` /
`cancelled`), created_at

Relationships: User 1—N Enrollments, GymClass 1—N Enrollments. CASCADE
DELETE on both FKs.

## API Flows

### Enroll
```
POST /enrollments
  → services.create_enrollment()
      - user ID derived from the JWT
      - idempotency lookup backed by a database unique constraint
      - conflicting reuse of a key with different booking details returns 409
      - validate capacity_available >= seats_requested
      - decrement capacity_available, insert enrollment row
  → { enrollment_id, status }
```

### Cancel
```
POST /enrollments/{enrollment_id}/cancel
  → services.cancel_enrollment()
      - validate enrollment is still active
      - increment capacity_available by seats_requested
      - mark enrollment cancelled
      - lock the enrollment row first to prevent double cancellation
  → enrollment detail
```

## Local Deployment
See [DEPLOYMENT.md](DEPLOYMENT.md).

## Testing Guide
See README/DEPLOYMENT for curl examples. `scripts/run_scenarios.py`
exercises enrollment retries, concurrent enrollments against a small
class, and invalid-input handling.

## Development Guidelines
- Keep business logic in `services.py`; routes stay thin.
- New endpoints get Pydantic validation.
- Mutating endpoints a client might retry should be idempotent.
- Class creation is administrator-only; member sign-up never grants admin access.
