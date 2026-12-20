
from datetime import datetime, timezone
import json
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


ClipDuration = Literal["15-30", "30-60", "60-90"]
ClipCount = Literal["3", "5", "10"]
VideoFormat = Literal["9:16", "16:9", "1:1"]
CaptionLanguage = Literal["english"]
CaptionStyle = Literal["default", "bold", "viral", "highlight"]
LayoutTemplate = Literal[
    "auto_detect",
    "blur_background",
    "full_screen",
    "streamer_gameplay",
    "split_screen",
]
ExportQuality = Literal["720p", "1080p"]


class ProjectGenerationSettingsCreate(SQLModel):
    clip_duration: ClipDuration = "15-30"
    number_of_clips: ClipCount = "3"
    video_format: VideoFormat = "9:16"

    caption_language: CaptionLanguage = "english"
    captions_enabled: bool = True
    caption_style: CaptionStyle = "default"
    layout_template: LayoutTemplate = "auto_detect"
    export_quality: ExportQuality = "1080p"

    # Retained for old database/API compatibility.
    viral_moment_style: Optional[str] = "balanced"

    generate_titles: bool = True
    generate_descriptions: bool = True
    generate_tags: bool = True
    render_config: Optional[dict] = None


class ProjectGenerationSettingsUpdate(SQLModel):
    clip_duration: Optional[ClipDuration] = None
    number_of_clips: Optional[ClipCount] = None
    video_format: Optional[VideoFormat] = None
    caption_language: Optional[CaptionLanguage] = None
    captions_enabled: Optional[bool] = None
    caption_style: Optional[CaptionStyle] = None
    layout_template: Optional[LayoutTemplate] = None
    export_quality: Optional[ExportQuality] = None

    # Legacy compatibility only; not a user-facing selection.
    viral_moment_style: Optional[str] = None

    generate_titles: Optional[bool] = None
    generate_descriptions: Optional[bool] = None
    generate_tags: Optional[bool] = None
    render_config: Optional[dict] = None


def settings_response(settings):
    result = settings.model_dump()
    try:
        result["render_config"] = json.loads(result.pop("render_config_json", "{}") or "{}")
    except (TypeError, ValueError):
        result["render_config"] = {}
        result.pop("render_config_json", None)
    return result


def verify_project(project_id: int, session: Session):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project


def find_project_settings(project_id: int, session: Session):
    statement = select(ProjectGenerationSettings).where(
        ProjectGenerationSettings.project_id == project_id
    )

    return session.exec(statement).first()


@router.get("/", response_model=dict)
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

    return settings_response(settings)


@router.put("/", response_model=dict)
def save_project_settings(
    project_id: int,
    settings_data: ProjectGenerationSettingsCreate,
    session: Session = Depends(get_session)
):
    verify_project(project_id, session)

    settings = find_project_settings(project_id, session)
    update_values = settings_data.model_dump()
    render_config = update_values.pop("render_config", None)
    if render_config is not None:
        update_values["render_config_json"] = json.dumps(render_config, ensure_ascii=False)

    if settings:
        for key, value in update_values.items():
            setattr(settings, key, value)

        settings.updated_at = datetime.now(timezone.utc)
    else:
        settings = ProjectGenerationSettings(
            project_id=project_id,
            **update_values
        )

    session.add(settings)
    session.commit()
    session.refresh(settings)

    return settings_response(settings)


@router.patch("/", response_model=dict)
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
            detail="Generation settings have not been saved for this project."
        )

    update_values = updated_data.model_dump(exclude_unset=True)
    if "render_config" in update_values:
        update_values["render_config_json"] = json.dumps(update_values.pop("render_config"), ensure_ascii=False)

    for key, value in update_values.items():
        setattr(settings, key, value)

    settings.updated_at = datetime.now(timezone.utc)

    session.add(settings)
    session.commit()
    session.refresh(settings)

    return settings_response(settings)
