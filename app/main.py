from fastapi import FastAPI
from app.db import init_db
from app.routes.auth import router as auth_router
from app.routes.classes import router as classes_router
from app.routes.enrollments import router as enrollments_router

app = FastAPI(title="Gym Class Booking API", version="1.0.0")

app.include_router(auth_router)
app.include_router(classes_router)
app.include_router(enrollments_router)


@app.on_event("startup")
def startup_event():
    init_db()


@app.get("/")
def root():
    return {"message": "Gym Class Booking API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}
