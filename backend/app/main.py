from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import engine, SessionLocal
from app.routers import router as task_router

app = FastAPI(
    title="DayForge API",
    description="Backend API for the DayForge productivity platform",
    version="1.0.0"
)
app.include_router(task_router)


# Database session management
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to DayForge API",
        "status": "running"
    }


# Health check endpoint
@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "backend": "running",
            "database": "connected"
        }

    except Exception:
        return {
            "status": "unhealthy",
            "backend": "running",
            "database": "disconnected"
        }