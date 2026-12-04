
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

from app.database import engine

from app.models.project import Project
from app.models.project_generation_settings import ProjectGenerationSettings
from app.models.processing_job import ProcessingJob
from app.models.generated_clip import GeneratedClip
from app.models.app_settings import AppSettings

from app.routers.projects import router as projects_router
from app.routers.project_settings import router as project_settings_router
from app.routers.processing_jobs import router as processing_jobs_router
from app.routers.generated_clips import router as generated_clips_router
from app.routers.app_settings import router as app_settings_router
from app.routers.source_intake import router as source_intake_router

from app.services.backup_service import (
    ensure_recent_automatic_backup,
    automatic_backup_scheduler,
)

from app.services.recovery_service import recover_interrupted_jobs


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create database tables
    SQLModel.metadata.create_all(engine)

    # Check recent automatic backup
    ensure_recent_automatic_backup()

    # Recover jobs interrupted by an unexpected shutdown
    recovered_count = recover_interrupted_jobs()

    print(
        f"[RECOVERY] Startup recovery completed. "
        f"Jobs recovered: {recovered_count}"
    )

    # Start automatic backup scheduler
    backup_task = asyncio.create_task(
        automatic_backup_scheduler()
    )

    print("[BACKUP] Background scheduler is active.")

    try:
        yield

    finally:
        # Stop backup scheduler safely
        backup_task.cancel()

        try:
            await backup_task

        except asyncio.CancelledError:
            print("[BACKUP] Scheduler stopped safely.")


app = FastAPI(
    title="DaniClip Studio API",
    description="Local AI-powered video creation backend",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(projects_router)
app.include_router(project_settings_router)
app.include_router(processing_jobs_router)
app.include_router(generated_clips_router)
app.include_router(app_settings_router)
app.include_router(source_intake_router)


@app.get("/")
def home():
    return {
        "application": "DaniClip Studio",
        "status": "running",
        "message": "Backend is working successfully!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/database-check")
def database_check():
    with engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")

    return {
        "database": "connected",
        "type": "SQLite",
        "status": "healthy"
    }
