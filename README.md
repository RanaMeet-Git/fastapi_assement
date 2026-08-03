# Gym Class Booking API

A FastAPI-based gym class enrollment system: members enroll (optionally
with guest spots) into classes with a fixed roster capacity, and can
cancel later.

## Quick Links
- 📖 [Deployment Guide](DEPLOYMENT.md)
- 📚 [Technical Documentation](DOCUMENTATION.md)
- 📝 [Assessment Brief](ASSESSMENT.md)
- 🔗 [API Docs](http://localhost:8000/docs) (after starting server)

## Prerequisites
- Python 3.11+, Docker, PostgreSQL (via Docker)

## Quick Start

```bash
docker run --name gym_pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_USER=postgres -e POSTGRES_DB=gymdb -p 5432:5432 -d postgres:16

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env  # PowerShell: Copy-Item .env.example .env
# Set DATABASE_URL and a long, random JWT_SECRET_KEY in .env

uvicorn app.main:app --reload --port 8000

python scripts/seed_data.py --all
```

## API Endpoints

**Create a member account**
```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"user_id": "MEMBER-001", "email": "member@example.com", "full_name": "Neha Kapoor", "password": "securepassword123"}'
```

**Sign in**
```bash
curl -X POST http://localhost:8000/auth/signin \
  -H "Content-Type: application/json" \
  -d '{"user_id": "MEMBER-001", "password": "securepassword123"}'
```

**View available classes**
```bash
curl http://localhost:8000/classes \
  -H "Authorization: Bearer <access_token>"
```

**Enroll yourself**
```bash
curl -X POST http://localhost:8000/enrollments \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"class_id": "CLASS-001", "seats_requested": 1, "idempotency_key": "enroll-1"}'
```

**List your enrollments**
```bash
curl http://localhost:8000/enrollments/me \
  -H "Authorization: Bearer <access_token>"
```

**Cancel an enrollment**
```bash
curl -X POST http://localhost:8000/enrollments/{enrollment_id}/cancel \
  -H "Authorization: Bearer <access_token>"
```

## Testing Scenarios

```bash
python scripts/run_scenarios.py --scenario all
python scripts/run_scenarios.py --scenario enrollment_retry
python scripts/run_scenarios.py --scenario concurrent_enrollment
```

Run `python scripts/seed_data.py --all` first. It creates local-only
administrator `ADMIN-001` with password `securepassword123`, which the
scenario runner uses to create classes. Never use that password in production.

An idempotency key may only be reused for the exact same class and seat count.
Conflicting reuse returns `409 Conflict`.

## Database migration

For an existing database, apply `sql/migrations/001_security_and_idempotency.sql`
before deployment. It adds the administrator flag and the database-enforced
unique idempotency key per user.

## Database Management

```bash
docker exec -i gym_pg psql -U postgres -d gymdb < sql/schema.sql
docker exec -i gym_pg psql -U postgres -d gymdb < sql/seed_data.sql
```

## Project Structure

```
gym-class-api/
├── app/
│   ├── main.py, config.py, db.py, models.py, schemas.py, services.py
│   ├── routes_users.py, routes_classes.py, routes_enrollments.py, auth.py
├── scripts/  (run_scenarios.py, seed_data.py)
├── sql/      (schema.sql, seed_data.sql)
├── requirements.txt, .gitignore
└── README.md, DEPLOYMENT.md, DOCUMENTATION.md, ASSESSMENT.md
```

## Development

FastAPI + SQLAlchemy 2.x + PostgreSQL + Pydantic v2. Schema is
auto-initialized on startup.
