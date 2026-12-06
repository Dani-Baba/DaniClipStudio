
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class CaptionTrack(SQLModel, table=True):
    """
    Stores an editable caption layer separately from
    the immutable original ASR transcript.
    """

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    project_id: int = Field(
        foreign_key="project.id",
        index=True
    )

    transcript_id: int = Field(
        foreign_key="originaltranscript.id",
        index=True
    )

    language: str = Field(default="en", index=True)

    track_name: str = Field(default="Default Captions")

    caption_data: str = Field(default="[]")

    style_data: str = Field(default="{}")

    revision: int = Field(default=1, ge=1)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
