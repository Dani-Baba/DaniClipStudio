from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class GeneratedClip(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    project_id: int = Field(
        foreign_key="project.id",
        index=True,
    )

    job_id: Optional[int] = Field(
        default=None,
        foreign_key="processingjob.id",
        index=True,
    )

    title: str
    file_path: str

    description: Optional[str] = None
    tags_json: str = Field(default="[]")

    start_time: float = Field(default=0)
    end_time: float = Field(default=0)
    duration: float = Field(default=0)

    captions_enabled: bool = Field(default=True)
    caption_style: str = Field(default="default")
    layout_template: str = Field(default="auto_detect")
    video_format: str = Field(default="9:16")
    export_quality: str = Field(default="1080p")

    render_settings_json: str = Field(default="{}")

    status: str = Field(default="completed", index=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )