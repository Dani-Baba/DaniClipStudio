import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import mimetypes

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from sqlmodel import SQLModel
from sqlalchemy import inspect

from app.database import DATABASE_FILE, engine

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

# Render templates API
from app.routers.render_templates import router as render_templates_router

# Backup services
from app.services.backup_service import (
    create_automatic_backup,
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


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


def run_database_migrations():
    """
    Safely migrate existing database columns.
    """

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    # ProcessingJob download quality migration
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

            print("[DATABASE] Added download_quality column.")
        else:
            print("[DATABASE] download_quality column already exists.")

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

    # Project thumbnail path migration
    if "project" not in existing_tables:
        print(
            "[DATABASE] Project table not found. "
            "Thumbnail migration skipped."
        )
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

            print("[DATABASE] Added project.thumbnail_path.")
        else:
            print("[DATABASE] thumbnail_path already exists.")

    # Generation-related migrations
    migrate_generation_database()

    print("[DATABASE] All database migrations completed.")


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Detect whether the database existed before startup.
    database_already_exists = DATABASE_FILE.is_file()

    # --------------------------------------------------
    # STEP 1: Protect an existing database before changes
    # --------------------------------------------------

    if database_already_exists:
        print(
            "[BACKUP] Existing database detected. "
            "Creating a verified pre-migration backup."
        )

        # If backup fails, its exception stops startup.
        create_automatic_backup()

        print(
            "[BACKUP] Pre-migration database backup verified."
        )

    else:
        print(
            "[DATABASE] Fresh installation detected. "
            "Database initialization will begin."
        )

    # --------------------------------------------------
    # STEP 2: Create missing database tables
    # --------------------------------------------------

    SQLModel.metadata.create_all(engine)

    print("[DATABASE] Database tables initialized.")

    # --------------------------------------------------
    # STEP 3: Run database migrations
    # --------------------------------------------------

    run_database_migrations()

    # --------------------------------------------------
    # STEP 4: Create initial backup for a fresh database
    # --------------------------------------------------

    if not database_already_exists:
        ensure_recent_automatic_backup()

    # --------------------------------------------------
    # STEP 5: Recover interrupted processing jobs
    # --------------------------------------------------

    recovered_count = recover_interrupted_jobs()

    print(
        f"[RECOVERY] Startup recovery completed. "
        f"Jobs recovered: {recovered_count}"
    )

    # --------------------------------------------------
    # STEP 6: Start background processing queue
    # --------------------------------------------------

    await start_processing_queue()

    print("[QUEUE] Background processing queue is active.")

    # --------------------------------------------------
    # STEP 7: Start automatic backup scheduler
    # --------------------------------------------------

    backup_task = asyncio.create_task(
        automatic_backup_scheduler()
    )

    print("[BACKUP] Background scheduler is active.")

    try:
        yield

    finally:
        # Stop processing queue.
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


# Register all API routers under /api
app.include_router(projects_router, prefix="/api")
app.include_router(project_settings_router, prefix="/api")
app.include_router(processing_jobs_router, prefix="/api")
app.include_router(generated_clips_router, prefix="/api")
app.include_router(app_settings_router, prefix="/api")
app.include_router(source_intake_router, prefix="/api")
app.include_router(captions_router, prefix="/api")
app.include_router(local_upload_router, prefix="/api")
app.include_router(render_templates_router, prefix="/api")


@app.get("/api/")
def api_home():
    return {
        "application": "DaniClip Studio",
        "status": "running",
        "message": "Backend is working successfully!"
    }


@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/database-check")
@app.get("/api/database-check")
def database_check():
    with engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")

    return {
        "database": "connected",
        "type": "SQLite",
        "status": "healthy"
    }


# Serve the React production frontend.
# This route also handles React client-side navigation.
@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str):

    if full_path == "api" or full_path.startswith("api/"):
        return JSONResponse(
            status_code=404,
            content={"detail": "API endpoint not found."}
        )

    index_file = FRONTEND_DIST / "index.html"

    if not index_file.is_file():
        return JSONResponse(
            status_code=503,
            content={
                "detail": (
                    "DaniClip frontend build is missing. "
                    "Please complete the frontend production build."
                )
            }
        )

    requested_path = (FRONTEND_DIST / full_path).resolve()

    try:
        requested_path.relative_to(FRONTEND_DIST.resolve())
    except ValueError:
        return JSONResponse(
            status_code=404,
            content={"detail": "File not found."}
        )

    if requested_path.is_file():
        media_type, _ = mimetypes.guess_type(str(requested_path))
        if requested_path.suffix.lower() == '.js':
            media_type = 'application/javascript'
        elif requested_path.suffix.lower() == '.css':
            media_type = 'text/css'
        return FileResponse(requested_path, media_type=media_type)

    return FileResponse(index_file)
