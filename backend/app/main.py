from pathlib import Path

from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import SUPABASE_PUBLISHABLE_KEY, SUPABASE_URL
from app.database import get_db
from app.goal_routers import router as goal_router
from app.planner import router as plan_router
from app.routers import router as task_router

app = FastAPI(
    title="DayForge API",
    description="Backend API for the DayForge productivity platform",
    version="1.0.0"
)

app.include_router(task_router)
app.include_router(goal_router)
app.include_router(plan_router)


# Public values the frontend needs for login (safe to expose because RLS is on)
@app.get("/config")
def public_config():
    return {
        "supabase_url": SUPABASE_URL,
        "supabase_key": SUPABASE_PUBLISHABLE_KEY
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


    except Exception as error:

        print("DB ERROR:", error, flush=True)

        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "backend": "running",
                "database": "disconnected"
            }
        )


# Serve the frontend. Keep this last, or it swallows the API routes.
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
