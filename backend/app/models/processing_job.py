
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class ProcessingJob(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    project_id: int = Field(foreign_key="project.id", index=True)

    job_type: str = Field(index=True)
    status: str = Field(default="queued", index=True)

    progress: int = Field(default=0)

    total_clips: int = Field(default=0)
    completed_clips: int = Field(default=0)

    error_message: Optional[str] = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    interrupted_at: Optional[datetime] = None
