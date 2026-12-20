
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import update
from sqlmodel import Session, SQLModel, Field, select

from app.database import get_session
from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.models.project_generation_settings import ProjectGenerationSettings
from app.models.generated_clip import GeneratedClip

from app.services.processing_queue_service import (
    enqueue_transcription_job,
    enqueue_generation_job,
    enqueue_clip_rerender_job,
)

from app.services.storage_service import (
    get_project_directory,
    ensure_project_storage,
)

from app.services.render_preset_service import clean_render_config


router = APIRouter(
    prefix="/processing-jobs",
    tags=["Processing Jobs"]
)


class ProcessingJobUpdate(SQLModel):
    status: Optional[str] = None
    progress: Optional[int] = Field(default=None, ge=0, le=100)
    total_clips: Optional[int] = Field(default=None, ge=0)
    completed_clips: Optional[int] = Field(default=None, ge=0)
    error_message: Optional[str] = None


class ClipRerenderSettings(SQLModel):
    captions_enabled: Optional[bool] = None

    caption_style: Optional[
        Literal["default", "bold", "viral", "highlight"]
    ] = None

    caption_position: Optional[
        Literal["top", "center", "bottom"]
    ] = None

    layout_template: Optional[
        Literal[
            "auto_detect",
            "blur_background",
            "full_screen",
            "streamer_gameplay",
            "split_screen",
        ]
    ] = None

    video_format: Optional[
        Literal["9:16", "16:9", "1:1"]
    ] = None

    export_quality: Optional[
        Literal["720p", "1080p"]
    ] = None

    render_config: Optional[dict] = None


@router.post("/", response_model=ProcessingJob)
def create_processing_job(
    job: ProcessingJob,
    session: Session = Depends(get_session)
):
    project = session.get(Project, job.project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    job.id = None

    session.add(job)
    session.commit()
    session.refresh(job)

    return job


@router.post(
    "/projects/{project_id}/transcription",
    response_model=ProcessingJob,
)
async def start_project_transcription(
    project_id: int,
    session: Session = Depends(get_session),
):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if not project.source_path:
        raise HTTPException(
            status_code=400,
            detail="This project does not have a local video source."
        )

    source_path = Path(project.source_path).expanduser()

    if not source_path.is_file():
        raise HTTPException(
            status_code=400,
            detail=f"Source video file not found: {source_path}"
        )

    job = ProcessingJob(
        project_id=project_id,
        job_type="transcription",
        status="queued",
        progress=0,
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    try:
        await enqueue_transcription_job(job.id)

    except Exception as exc:
        print(
            f"[API] Transcription job {job.id} saved "
            f"but not enqueued: {exc}"
        )

        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Transcription job was saved but the "
                    "background queue is unavailable."
                ),
                "job_id": job.id,
            },
        )

    return job


@router.post(
    "/projects/{project_id}/generate",
    response_model=ProcessingJob,
)
async def start_project_generation(
    project_id: int,
    session: Session = Depends(get_session),
):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if not project.source_path:
        raise HTTPException(
            status_code=400,
            detail=(
                "This project has no local source video. "
                "Download or upload the source first."
            )
        )

    source_path = Path(project.source_path).expanduser()

    if not source_path.is_file():
        raise HTTPException(
            status_code=400,
            detail="The project's source video file does not exist."
        )

    settings = session.exec(
        select(ProjectGenerationSettings).where(
            ProjectGenerationSettings.project_id == project_id
        )
    ).first()

    if not settings:
        raise HTTPException(
            status_code=400,
            detail="Save generation settings before generating clips."
        )

    if settings.clip_duration not in ("15-30", "30-60", "60-90"):
        raise HTTPException(
            status_code=400,
            detail="Select a valid clip duration."
        )

    if settings.number_of_clips not in ("3", "5", "10"):
        raise HTTPException(
            status_code=400,
            detail="Select 3, 5 or 10 clips."
        )

    fusion_path = (
        get_project_directory(project_id)
        / "analysis"
        / "results"
        / "transcript_visual_fusion.json"
    )

    if not fusion_path.is_file():
        raise HTTPException(
            status_code=409,
            detail=(
                "Video analysis is not ready. Complete transcription "
                "and transcript-visual fusion analysis first."
            )
        )

    active_statement = select(ProcessingJob).where(
        ProcessingJob.project_id == project_id,
        ProcessingJob.job_type == "generation",
        ProcessingJob.status.in_(["queued", "processing"]),
    )

    active_job = session.exec(active_statement).first()

    if active_job:
        raise HTTPException(
            status_code=409,
            detail={
                "message": (
                    "A generation job is already queued "
                    "or processing for this project."
                ),
                "job_id": active_job.id,
                "status": active_job.status,
            },
        )

    job = ProcessingJob(
        project_id=project_id,
        job_type="generation",
        status="queued",
        progress=0,
        total_clips=int(settings.number_of_clips),
        completed_clips=0,
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    try:
        await enqueue_generation_job(job.id)

    except Exception as exc:
        print(
            f"[API] Generation job {job.id} saved "
            f"but not enqueued: {exc}"
        )

        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Generation job was saved but the "
                    "background queue is unavailable."
                ),
                "job_id": job.id,
            },
        )

    return job


@router.post(
    "/projects/{project_id}/clips/{clip_id}/rerender",
    response_model=ProcessingJob,
)
async def start_clip_rerender(
    project_id: int,
    clip_id: int,
    settings_data: ClipRerenderSettings,
    session: Session = Depends(get_session),
):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    if not project.source_path:
        raise HTTPException(
            status_code=400,
            detail="Project source video is missing."
        )

    source_path = Path(project.source_path).expanduser()

    if not source_path.is_file():
        raise HTTPException(
            status_code=400,
            detail="Original source video file does not exist."
        )

    clip = session.get(GeneratedClip, clip_id)

    if not clip or clip.project_id != project_id:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found in this project."
        )

    if clip.status != "completed":
        raise HTTPException(
            status_code=409,
            detail="Only completed clips can be re-rendered."
        )

    if not clip.file_path:
        raise HTTPException(
            status_code=404,
            detail="Existing clip file path is missing."
        )

    clips_directory = (
        ensure_project_storage(project_id)["clips"]
    ).resolve()

    try:
        existing_clip_path = Path(
            clip.file_path
        ).resolve(strict=True)

    except (OSError, RuntimeError):
        raise HTTPException(
            status_code=404,
            detail="Existing clip video file is missing."
        )

    if (
        existing_clip_path.parent != clips_directory
        or not existing_clip_path.is_file()
    ):
        raise HTTPException(
            status_code=403,
            detail="Clip file path failed the security check."
        )

    active_job = session.exec(
        select(ProcessingJob).where(
            ProcessingJob.project_id == project_id,
            ProcessingJob.job_type == "clip_rerender",
            ProcessingJob.status.in_(["queued", "processing"]),
        )
    ).first()

    if active_job:
        raise HTTPException(
            status_code=409,
            detail={
                "message": (
                    "Another clip re-render is already "
                    "queued or processing for this project."
                ),
                "job_id": active_job.id,
                "status": active_job.status,
            },
        )

    request_settings = settings_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    if "render_config" in request_settings:
        try:
            request_settings["render_config"] = clean_render_config(
                request_settings["render_config"]
            )
        except (TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid render configuration: {exc}",
            ) from exc

    storage = ensure_project_storage(project_id)

    temporary_directory = Path(
        storage["temporary"]
    ).resolve()

    job = ProcessingJob(
        project_id=project_id,
        job_type="clip_rerender",
        status="queued",
        progress=0,
        total_clips=1,
        completed_clips=0,
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    request_path = (
        temporary_directory
        / f"clip_rerender_{job.id}.json"
    )

    request_data = {
        "clip_id": clip_id,
        "settings": request_settings,
    }

    try:
        request_path.write_text(
            json.dumps(
                request_data,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        await enqueue_clip_rerender_job(job.id)

    except Exception as exc:
        print(
            f"[API] Clip re-render job {job.id} "
            f"could not be enqueued: {exc}"
        )

        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Re-render job was saved but could not "
                    "be added to the processing queue. "
                    "It can be restored after application restart."
                ),
                "job_id": job.id,
            },
        )

    return job


@router.get("/", response_model=List[ProcessingJob])
def get_processing_jobs(
    project_id: Optional[int] = Query(default=None, ge=1),
    session: Session = Depends(get_session)
):
    statement = select(ProcessingJob)

    if project_id is not None:
        statement = statement.where(
            ProcessingJob.project_id == project_id
        )

    statement = statement.order_by(ProcessingJob.id.desc())

    return session.exec(statement).all()


@router.get("/{job_id}", response_model=ProcessingJob)
def get_processing_job(
    job_id: int,
    session: Session = Depends(get_session)
):
    job = session.get(ProcessingJob, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Processing job not found"
        )

    return job


@router.post(
    "/{job_id}/cancel",
    response_model=ProcessingJob
)
def cancel_processing_job(
    job_id: int,
    session: Session = Depends(get_session),
):
    job = session.get(ProcessingJob, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Processing job not found"
        )

    if job.job_type != "download":
        raise HTTPException(
            status_code=409,
            detail=(
                "Only source download jobs can currently be cancelled."
            )
        )

    if job.status in ("cancelled", "cancelling"):
        return job

    if job.status in ("completed", "failed", "interrupted"):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot cancel a job with status '{job.status}'."
        )

    now = datetime.now(timezone.utc)

    queued_statement = (
        update(ProcessingJob)
        .where(
            ProcessingJob.id == job_id,
            ProcessingJob.job_type == "download",
            ProcessingJob.status == "queued",
        )
        .values(
            status="cancelled",
            completed_at=now,
            error_message=None,
        )
    )

    queued_result = session.exec(queued_statement)

    if queued_result.rowcount == 1:
        session.commit()
        session.refresh(job)
        return job

    processing_statement = (
        update(ProcessingJob)
        .where(
            ProcessingJob.id == job_id,
            ProcessingJob.job_type == "download",
            ProcessingJob.status == "processing",
        )
        .values(status="cancelling")
    )

    processing_result = session.exec(processing_statement)

    if processing_result.rowcount == 1:
        session.commit()
        session.refresh(job)
        return job

    session.rollback()
    session.refresh(job)

    if job.status in ("cancelled", "cancelling"):
        return job

    raise HTTPException(
        status_code=409,
        detail=f"Job status changed. Current status: '{job.status}'."
    )


@router.patch("/{job_id}", response_model=ProcessingJob)
def update_processing_job(
    job_id: int,
    updated_data: ProcessingJobUpdate,
    session: Session = Depends(get_session)
):
    job = session.get(ProcessingJob, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Processing job not found"
        )

    update_values = updated_data.model_dump(
        exclude_unset=True
    )

    for key, value in update_values.items():
        setattr(job, key, value)

    if job.status == "processing" and job.started_at is None:
        job.started_at = datetime.now(timezone.utc)

    if job.status in ("completed", "failed", "cancelled"):
        job.completed_at = datetime.now(timezone.utc)

    session.add(job)
    session.commit()
    session.refresh(job)

    return job
