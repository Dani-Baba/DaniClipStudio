from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class ProjectGenerationSettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    project_id: int = Field(
        foreign_key="project.id",
        unique=True,
        index=True,
    )

    clip_duration: str = Field(default="15-30")
    number_of_clips: str = Field(default="3")
    video_format: str = Field(default="9:16")

    caption_language: str = Field(default="english")
    captions_enabled: bool = Field(default=True)
    caption_style: str = Field(default="default")
    layout_template: str = Field(default="auto_detect")

    # Per-project caption, layout, and visual appearance configuration.
    render_config_json: str = Field(default="{}")

    # Per-project caption, layout, and visual appearance configuration.
    render_config_json: str = Field(default="{}")

    export_quality: str = Field(default="1080p")

    # Legacy field retained for existing database compatibility.
    viral_moment_style: str = Field(default="balanced")

    generate_titles: bool = Field(default=True)
    generate_descriptions: bool = Field(default=True)
    generate_tags: bool = Field(default=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )