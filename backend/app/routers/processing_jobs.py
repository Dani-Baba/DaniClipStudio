
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, SQLModel, Field, select

from app.database import get_session
from app.models.project import Project
from app.models.processing_job import ProcessingJob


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
