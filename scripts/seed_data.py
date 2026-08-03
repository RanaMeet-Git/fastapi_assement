#!/usr/bin/env python3
"""Development-only database bootstrap script.

This script intentionally writes directly to the local database because the
member API does not expose class or user-management endpoints.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.auth import hash_password
from app.db import SessionLocal
from app.models import GymClass, User
from app import services

SEED_PASSWORD = "securepassword123"


def seed_user(user_id, email, full_name, phone=None, is_admin=False):
    print(f"Creating member {user_id}...")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.user_id == user_id).first()
        if user:
            if not user.hashed_password:
                user.hashed_password = hash_password(SEED_PASSWORD)
            if is_admin and not user.is_admin:
                user.is_admin = True
            db.commit()
            print(f"[OK] Member already exists: {user_id}")
            return True

        user = User(
            user_id=user_id,
            email=email,
            full_name=full_name,
            phone=phone,
            hashed_password=hash_password(SEED_PASSWORD),
            is_active=True,
            is_admin=is_admin,
        )
        db.add(user)
        db.commit()
        print(f"[OK] Member created: {user_id} - {full_name} ({email})")
        return True
    except Exception as error:
        db.rollback()
        print(f"[ERROR] Failed to create member: {error}")
        return False
    finally:
        db.close()


def seed_class(class_id, name, instructor, scheduled_at, capacity_total=20):
    print(f"Creating class {class_id} ({capacity_total} spots)...")
    db = SessionLocal()
    try:
        if db.query(GymClass).filter(GymClass.class_id == class_id).first():
            print(f"[OK] Class already exists: {class_id}")
            return True

        from app.schemas import GymClassCreate
        gym_class = services.create_class(
            db,
            GymClassCreate(
                class_id=class_id,
                name=name,
                instructor=instructor,
                scheduled_at=scheduled_at,
                capacity_total=capacity_total,
            ),
        )
        print(f"[OK] Class created: {gym_class.class_id} - {gym_class.name}")
        return True
    except Exception as error:
        db.rollback()
        print(f"[ERROR] Failed to create class: {error}")
        return False
    finally:
        db.close()


def seed_enrollments(user_id, class_id, count=1):
    print(f"\nCreating {count} sample enrollment(s) for {user_id}...")
    db = SessionLocal()
    try:
        for i in range(count):
            enrollment = services.create_enrollment(
                db, user_id, class_id, 1, f"seed-enroll-{user_id}-{i}"
            )
            print(f"[OK] Enrollment created: {enrollment.id}")
    except Exception as error:
        db.rollback()
        print(f"[ERROR] Failed to create enrollment: {error}")
    finally:
        db.close()


def seed_classes_and_members():
    classes = [
        ("CLASS-001", "Sunrise Yoga", "Meera Nair", "2026-08-05T06:30:00", 20),
        ("CLASS-002", "HIIT Bootcamp", "Karan Singh", "2026-08-05T18:00:00", 15),
    ]
    members = [
        ("MEMBER-001", "neha.kapoor@example.com", "Neha Kapoor", "+91-9876543210"),
        ("MEMBER-002", "arjun.mehta@example.com", "Arjun Mehta", "+91-9876543211"),
    ]

    seed_user("ADMIN-001", "admin@example.com", "Gym Administrator", is_admin=True)

    print("=" * 60)
    print("Seeding classes")
    print("=" * 60)
    for class_id, name, instructor, scheduled_at, capacity in classes:
        seed_class(class_id, name, instructor, scheduled_at, capacity)

    print("\n" + "=" * 60)
    print("Seeding members")
    print("=" * 60)
    for user_id, email, full_name, phone in members:
        print(f"\n--- Processing {user_id} ---")
        if seed_user(user_id, email, full_name, phone):
            seed_enrollments(user_id, "CLASS-001", 1)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        seed_classes_and_members()
    else:
        user_id = sys.argv[1] if len(sys.argv) > 1 else "MEMBER-001"
        email = sys.argv[2] if len(sys.argv) > 2 else f"{user_id.lower()}@example.com"
        full_name = sys.argv[3] if len(sys.argv) > 3 else "Test Member"

        print(f"Starting data seeding for member: {user_id}\n")
        seed_class("CLASS-001", "Sunrise Yoga", "Meera Nair", "2026-08-05T06:30:00", 20)
        if seed_user(user_id, email, full_name, "+91-9876543210"):
            seed_enrollments(user_id, "CLASS-001", 1)

        print(f"\n[OK] Seeding complete! Sign in with password: {SEED_PASSWORD}")


if __name__ == "__main__":
    main()
