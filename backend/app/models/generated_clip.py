
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class GeneratedClip(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    project_id: int = Field(foreign_key="project.id", index=True)
    job_id: Optional[int] = Field(
        default=None,
        foreign_key="processingjob.id",
        index=True
    )

    title: str
    file_path: str

    start_time: float = Field(default=0)
    end_time: float = Field(default=0)
    duration: float = Field(default=0)

    status: str = Field(default="completed", index=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
