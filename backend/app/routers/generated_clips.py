
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, SQLModel, Field, select

from app.database import get_session
from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.models.generated_clip import GeneratedClip


router = APIRouter(
    prefix="/generated-clips",
    tags=["Generated Clips"]
)


class GeneratedClipUpdate(SQLModel):
    title: Optional[str] = None
    file_path: Optional[str] = None
    start_time: Optional[float] = Field(default=None, ge=0)
    end_time: Optional[float] = Field(default=None, ge=0)
    duration: Optional[float] = Field(default=None, ge=0)
    status: Optional[str] = None


@router.post("/", response_model=GeneratedClip)
def create_generated_clip(
    clip: GeneratedClip,
    session: Session = Depends(get_session)
):
    project = session.get(Project, clip.project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if clip.job_id is not None:
        job = session.get(ProcessingJob, clip.job_id)

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Processing job not found"
            )

        if job.project_id != clip.project_id:
            raise HTTPException(
                status_code=400,
                detail="Processing job does not belong to this project"
            )

    clip.id = None

    session.add(clip)
    session.commit()
    session.refresh(clip)

    return clip


@router.get("/", response_model=List[GeneratedClip])
def get_generated_clips(
    project_id: Optional[int] = None,
    session: Session = Depends(get_session)
):
    statement = select(GeneratedClip).order_by(
        GeneratedClip.id.desc()
    )

    if project_id is not None:
        statement = statement.where(
            GeneratedClip.project_id == project_id
        )

    return session.exec(statement).all()


@router.get("/{clip_id}", response_model=GeneratedClip)
def get_generated_clip(
    clip_id: int,
    session: Session = Depends(get_session)
):
    clip = session.get(GeneratedClip, clip_id)

    if not clip:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found"
        )

    return clip


@router.patch("/{clip_id}", response_model=GeneratedClip)
def update_generated_clip(
    clip_id: int,
    updated_data: GeneratedClipUpdate,
    session: Session = Depends(get_session)
):
    clip = session.get(GeneratedClip, clip_id)

    if not clip:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found"
        )

    update_values = updated_data.model_dump(
        exclude_unset=True
    )

    for key, value in update_values.items():
        setattr(clip, key, value)

    session.add(clip)
    session.commit()
    session.refresh(clip)

    return clip


@router.delete(
    "/{clip_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_generated_clip(
    clip_id: int,
    session: Session = Depends(get_session)
):
    clip = session.get(GeneratedClip, clip_id)

    if not clip:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found"
        )

    session.delete(clip)
    session.commit()

    return None
