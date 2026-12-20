
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel
from sqlalchemy import inspect

from app.database import engine

# Existing database models
from app.models.project import Project
from app.models.project_generation_settings import ProjectGenerationSettings
from app.models.processing_job import ProcessingJob
from app.models.generated_clip import GeneratedClip
from app.models.app_settings import AppSettings

# Transcript and caption database models
from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord
from app.models.caption_track import CaptionTrack

# Existing API routers
from app.routers.projects import router as projects_router
from app.routers.project_settings import router as project_settings_router
from app.routers.processing_jobs import router as processing_jobs_router
from app.routers.generated_clips import router as generated_clips_router
from app.routers.app_settings import router as app_settings_router
from app.routers.source_intake import router as source_intake_router
from app.routers.captions import router as captions_router
from app.routers.local_upload import router as local_upload_router

# Phase 1: Render templates API
from app.routers.render_templates import router as render_templates_router

# Backup services
from app.services.backup_service import (
    ensure_recent_automatic_backup,
    automatic_backup_scheduler,
)

# Recovery service
from app.services.recovery_service import recover_interrupted_jobs

# Background processing queue
from app.services.processing_queue_service import (
    start_processing_queue,
    stop_processing_queue,
)

# Generation database migration
from app.services.generation_migration_service import (
    migrate_generation_database,
)


def run_database_migrations():
    """
    Safely migrate existing database columns.

    Includes:
    - ProcessingJob download_quality
    - Project thumbnail_path
    - Generation settings columns
    - GeneratedClip metadata and rendering settings
    """

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    # ProcessingJob download quality migration.
    if "processingjob" not in existing_tables:
        print(
            "[DATABASE] ProcessingJob table not found. "
            "Download quality migration skipped."
        )
    else:
        existing_columns = {
            column["name"]
            for column in inspector.get_columns("processingjob")
        }

        if "download_quality" not in existing_columns:
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    """
                    ALTER TABLE processingjob
                    ADD COLUMN download_quality
                    VARCHAR NOT NULL DEFAULT '1080p'
                    """
                )

            print(
                "[DATABASE] Added processingjob.download_quality "
                "with 1080p default."
            )
        else:
            print(
                "[DATABASE] download_quality column already exists."
            )

        # Normalize old or unsupported values.
        with engine.begin() as connection:
            result = connection.exec_driver_sql(
                """
                UPDATE processingjob
                SET download_quality = '1080p'
                WHERE download_quality IS NULL
                   OR download_quality NOT IN (
                       '480p',
                       '720p',
                       '1080p'
                   )
                """
            )

            normalized_count = result.rowcount

        print(
            f"[DATABASE] Invalid download quality values "
            f"normalized: {normalized_count}"
        )

    # Project thumbnail path migration.
    if "project" not in existing_tables:
        print("[DATABASE] Project table not found. Thumbnail migration skipped.")
    else:
        project_columns = {
            column["name"]
            for column in inspector.get_columns("project")
        }

        if "thumbnail_path" not in project_columns:
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    """
                    ALTER TABLE project
                    ADD COLUMN thumbnail_path VARCHAR
                    """
                )

            print("[DATABASE] Added project.thumbnail_path successfully.")
        else:
            print("[DATABASE] Project thumbnail_path column already exists.")

    # Add generation-related columns without deleting existing data.
    migrate_generation_database()

    print("[DATABASE] All database migrations completed.")


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create missing database tables.
    SQLModel.metadata.create_all(engine)

    # Migrate existing database columns.
    run_database_migrations()

    # Check recent automatic backup.
    ensure_recent_automatic_backup()

    # Recover jobs interrupted by unexpected shutdown.
    recovered_count = recover_interrupted_jobs()

    print(
        f"[RECOVERY] Startup recovery completed. "
        f"Jobs recovered: {recovered_count}"
    )

    # Start persistent processing queue.
    await start_processing_queue()

    print("[QUEUE] Background processing queue is active.")

    # Start automatic backup scheduler.
    backup_task = asyncio.create_task(
        automatic_backup_scheduler()
    )

    print("[BACKUP] Background scheduler is active.")

    try:
        yield

    finally:
        # Finish active processing and stop queue safely.
        await stop_processing_queue()

        # Stop backup scheduler.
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


# Register existing API routers.
app.include_router(projects_router)
app.include_router(project_settings_router)
app.include_router(processing_jobs_router)
app.include_router(generated_clips_router)
app.include_router(app_settings_router)
app.include_router(source_intake_router)
app.include_router(captions_router)
app.include_router(local_upload_router)

# Phase 1: Register render templates API.
app.include_router(render_templates_router)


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
