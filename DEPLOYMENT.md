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

## 5. Configure (optional)
```bash
# .env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/gymdb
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
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"user_id": "MEMBER-001", "email": "member@example.com", "full_name": "Neha Kapoor"}'

curl -X POST http://localhost:8000/classes \
  -H "Content-Type: application/json" \
  -d '{"class_id": "CLASS-001", "name": "Sunrise Yoga", "instructor": "Meera Nair", "scheduled_at": "2026-08-05T06:30:00", "capacity_total": 20}'

curl -X POST http://localhost:8000/enrollments \
  -H "Content-Type: application/json" \
  -d '{"user_id": "MEMBER-001", "class_id": "CLASS-001", "seats_requested": 1, "idempotency_key": "test-1"}'

curl -X POST http://localhost:8000/enrollments/{enrollment_id}/cancel
```
