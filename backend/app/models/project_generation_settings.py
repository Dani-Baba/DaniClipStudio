
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class ProjectGenerationSettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    project_id: int = Field(
        foreign_key="project.id",
        unique=True,
        index=True
    )

    clip_duration: str = Field(default="auto")
    number_of_clips: str = Field(default="auto")
    video_format: str = Field(default="9:16")
    caption_language: str = Field(default="auto")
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
