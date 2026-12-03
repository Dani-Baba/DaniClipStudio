
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class AppSettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    setting_key: str = Field(unique=True, index=True)
    setting_value: Optional[str] = None

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
