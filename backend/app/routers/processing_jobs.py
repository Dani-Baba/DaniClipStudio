
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlmodel import Session, SQLModel, Field, select

from app.database import get_session
from app.models.project import Project
from app.models.processing_job import ProcessingJob

from app.services.processing_queue_service import (
    enqueue_transcription_job,
)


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
            detail="This project does not have a local video source. URL downloading is not implemented yet."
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
            f"[API] Job {job.id} saved but not enqueued: {exc}"
        )

        raise HTTPException(
            status_code=503,
            detail={
                "message": "Transcription job was saved but the background queue is unavailable. It will be restored when the application restarts.",
                "job_id": job.id,
            },
        )

    return job


@router.get("/", response_model=List[ProcessingJob])
def get_processing_jobs(
    session: Session = Depends(get_session)
):
    statement = select(ProcessingJob).order_by(
        ProcessingJob.id.desc()
    )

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


@router.post("/{job_id}/cancel", response_model=ProcessingJob)
def cancel_processing_job(
    job_id: int,
    session: Session = Depends(get_session),
):
    """
    Cancel a queued download immediately or request cancellation
    of an active download. Active downloads become cancelled
    after the worker has stopped and cleaned up temporary files.
    """

    job = session.get(ProcessingJob, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Processing job not found"
        )

    if job.job_type != "download":
        raise HTTPException(
            status_code=409,
            detail="Only source download jobs can be cancelled."
        )

    if job.status == "cancelled":
        return job

    if job.status == "cancelling":
        return job

    if job.status in ("completed", "failed", "interrupted"):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot cancel a job with status '{job.status}'."
        )

    now = datetime.now(timezone.utc)

    # First try to cancel a job that has not started.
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

    # If the worker has already claimed it, request cancellation.
    processing_statement = (
        update(ProcessingJob)
        .where(
            ProcessingJob.id == job_id,
            ProcessingJob.job_type == "download",
            ProcessingJob.status == "processing",
        )
        .values(
            status="cancelling",
        )
    )

    processing_result = session.exec(processing_statement)

    if processing_result.rowcount == 1:
        session.commit()
        session.refresh(job)
        return job

    session.rollback()
    session.refresh(job)

    # Handle a concurrent cancellation request safely.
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
