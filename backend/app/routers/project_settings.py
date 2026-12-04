
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, SQLModel, select

from app.database import get_session
from app.models.project import Project
from app.models.project_generation_settings import ProjectGenerationSettings


router = APIRouter(
    prefix="/projects/{project_id}/settings",
    tags=["Project Generation Settings"]
)


class ProjectGenerationSettingsCreate(SQLModel):
    clip_duration: Literal["auto", "15-30", "30-60", "60-90"] = "auto"
    number_of_clips: Literal["auto", "3", "5", "10"] = "auto"
    video_format: Literal["9:16", "16:9", "1:1"] = "9:16"

    caption_language: Literal[
        "auto", "english", "urdu", "roman_urdu", "hindi"
    ] = "auto"

    viral_moment_style: Literal[
        "balanced",
        "high_engagement",
        "funny",
        "educational",
        "gaming"
    ] = "balanced"

    generate_titles: bool = True
    generate_descriptions: bool = True
    generate_tags: bool = True


class ProjectGenerationSettingsUpdate(SQLModel):
    clip_duration: Optional[
        Literal["auto", "15-30", "30-60", "60-90"]
    ] = None

    number_of_clips: Optional[
        Literal["auto", "3", "5", "10"]
    ] = None

    video_format: Optional[
        Literal["9:16", "16:9", "1:1"]
    ] = None

    caption_language: Optional[
        Literal["auto", "english", "urdu", "roman_urdu", "hindi"]
    ] = None

    viral_moment_style: Optional[
        Literal[
            "balanced",
            "high_engagement",
            "funny",
            "educational",
            "gaming"
        ]
    ] = None

    generate_titles: Optional[bool] = None
    generate_descriptions: Optional[bool] = None
    generate_tags: Optional[bool] = None


def verify_project(project_id: int, session: Session):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project


def find_project_settings(
    project_id: int,
    session: Session
):
    statement = select(ProjectGenerationSettings).where(
        ProjectGenerationSettings.project_id == project_id
    )

    return session.exec(statement).first()


@router.get("/", response_model=ProjectGenerationSettings)
def get_project_settings(
    project_id: int,
    session: Session = Depends(get_session)
):
    verify_project(project_id, session)

    settings = find_project_settings(project_id, session)

    if not settings:
        raise HTTPException(
            status_code=404,
            detail="Generation settings not found for this project"
        )

    return settings


@router.put("/", response_model=ProjectGenerationSettings)
def save_project_settings(
    project_id: int,
    settings_data: ProjectGenerationSettingsCreate,
    session: Session = Depends(get_session)
):
    verify_project(project_id, session)

    settings = find_project_settings(project_id, session)

    if settings:
        update_values = settings_data.model_dump()

        for key, value in update_values.items():
            setattr(settings, key, value)

        settings.updated_at = datetime.now(timezone.utc)

    else:
        settings = ProjectGenerationSettings(
            project_id=project_id,
            **settings_data.model_dump()
        )

    session.add(settings)
    session.commit()
    session.refresh(settings)

    return settings


@router.patch("/", response_model=ProjectGenerationSettings)
def update_project_settings(
    project_id: int,
    updated_data: ProjectGenerationSettingsUpdate,
    session: Session = Depends(get_session)
):
    verify_project(project_id, session)

    settings = find_project_settings(project_id, session)

    if not settings:
        raise HTTPException(
            status_code=404,
            detail="Generation settings not found for this project"
        )

    update_values = updated_data.model_dump(exclude_unset=True)

    for key, value in update_values.items():
        setattr(settings, key, value)

    settings.updated_at = datetime.now(timezone.utc)

    session.add(settings)
    session.commit()
    session.refresh(settings)

    return settings
