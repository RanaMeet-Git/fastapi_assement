# Gym Class Booking API - Deployment Guide

## Prerequisites
- Python 3.11+, Docker, pip, Git

## 1. Clone
```bash
git clone <repository-url>
cd gym-class-api
```

## 2. PostgreSQL
```bash
docker run --name gym_pg \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_USER=postgres -e POSTGRES_DB=gymdb \
  -p 5432:5432 -d postgres:16
```
```bash
docker ps | grep gym_pg
docker stop gym_pg && docker rm gym_pg   # fresh start
```

## 3. Virtual environment
```bash
python3.11 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

## 4. Install dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## 5. Configure
```bash
# .env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/gymdb
JWT_SECRET_KEY=replace-with-a-long-random-secret
```

For an existing database, apply the migration before starting the new version:

```bash
docker exec -i gym_pg psql -U postgres -d gymdb < sql/migrations/001_security_and_idempotency.sql
```

## 6. Run
```bash
uvicorn app.main:app --reload --port 8000
```

## 7. Verify
```bash
curl http://localhost:8000/health
```
Swagger UI: http://localhost:8000/docs

## 8. Seed data (optional)
```bash
python scripts/seed_data.py --all
```

## Testing Guide

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"user_id": "MEMBER-001", "email": "member@example.com", "full_name": "Neha Kapoor", "password": "securepassword123"}'

curl -X POST http://localhost:8000/auth/signin \
  -H "Content-Type: application/json" \
  -d '{"user_id": "MEMBER-001", "password": "securepassword123"}'

curl -X POST http://localhost:8000/enrollments \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"class_id": "CLASS-001", "seats_requested": 1, "idempotency_key": "test-1"}'

curl -X POST http://localhost:8000/enrollments/{enrollment_id}/cancel \
  -H "Authorization: Bearer <access_token>"
```
