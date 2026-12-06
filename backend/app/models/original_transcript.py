
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class OriginalTranscript(SQLModel, table=True):
    """
    Stores the original, unedited ASR transcript.

    Original transcript data must remain separate from
    all user-edited caption tracks.
    """

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    project_id: int = Field(
        foreign_key="project.id",
        index=True
    )

    job_id: Optional[int] = Field(
        default=None,
        foreign_key="processingjob.id",
        index=True
    )

    language: str = Field(default="en", index=True)

    engine: str = Field(default="sherpa-onnx")

    model_name: str = Field(
        default="sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
    )

    model_version: str = Field(default="0.6b-v2-int8")

    audio_duration: float = Field(default=0)

    full_text: str = Field(default="")

    status: str = Field(default="pending", index=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
