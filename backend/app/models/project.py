from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str = Field(index=True)
    description: Optional[str] = None

    source_type: Optional[str] = None
    source_path: Optional[str] = None
    source_url: Optional[str] = None

    # Permanently saved project thumbnail image path.
    thumbnail_path: Optional[str] = None

    status: str = Field(default="created", index=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )