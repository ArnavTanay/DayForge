import os
from pathlib import Path

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.analytics_routers import router as analytics_router
from app.auth import SUPABASE_PUBLISHABLE_KEY, SUPABASE_URL
from app.chat_routers import router as chat_router
from app.data_routers import router as data_router
from app.database import get_db
from app.goal_routers import router as goal_router
from app.habit_routers import router as habit_router
from app.planner import router as plan_router
from app.profile_routers import router as profile_router
from app.resource_routers import routers as resource_routers
from app.routers import router as task_router

app = FastAPI(
    title="DayForge API",
    description="Backend API for the DayForge productivity platform",
    version="1.0.0"
)

# Only these web addresses may call the API from a browser
FRONTEND_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(profile_router)
app.include_router(task_router)
app.include_router(goal_router)
app.include_router(habit_router)
app.include_router(plan_router)
app.include_router(analytics_router)
app.include_router(data_router)
app.include_router(chat_router)
for resource_router in resource_routers:
    app.include_router(resource_router)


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
