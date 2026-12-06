
from typing import Optional

from sqlmodel import SQLModel, Field


class TranscriptWord(SQLModel, table=True):
    """
    Stores individual words from the immutable original
    transcript, including timestamps and uncertainty data.
    """

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    transcript_id: int = Field(
        foreign_key="originaltranscript.id",
        index=True
    )

    word_index: int = Field(index=True)

    word: str

    start_time: float = Field(ge=0)

    end_time: float = Field(ge=0)

    is_uncertain: bool = Field(default=False)

    uncertainty_reason: Optional[str] = None

    chunk_index: Optional[int] = Field(
        default=None,
        ge=1
    )
