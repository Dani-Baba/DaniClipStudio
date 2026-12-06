
import math
from typing import Any, Mapping, Optional, Sequence

from sqlmodel import Session

from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord


DEFAULT_MODEL_NAME = (
    "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
)

DEFAULT_MODEL_VERSION = "0.6b-v2-int8"


def _validate_non_negative_number(
    value: Any,
    field_name: str,
) -> float:

    try:
        number = float(value)

    except (TypeError, ValueError):
        raise ValueError(
            f"{field_name} must be a valid number."
        )

    if not math.isfinite(number) or number < 0:
        raise ValueError(
            f"{field_name} must be finite and non-negative."
        )

    return number


def save_original_transcript(
    session: Session,
    *,
    project_id: int,
    words: Sequence[Mapping[str, Any]],
    audio_duration: float,
    full_text: str,
    job_id: Optional[int] = None,
    language: str = "en",
    engine: str = "sherpa-onnx",
    model_name: str = DEFAULT_MODEL_NAME,
    model_version: str = DEFAULT_MODEL_VERSION,
    commit: bool = True,
) -> OriginalTranscript:
    """
    Save an immutable original ASR transcript and its words.

    commit=True:
        Save and commit immediately. This preserves the
        existing behavior for current callers.

    commit=False:
        Flush records but leave the transaction open.
        The caller must commit or roll back.
    """

    if not isinstance(project_id, int) or project_id <= 0:
        raise ValueError(
            "project_id must be a positive integer."
        )

    if job_id is not None:
        if (
            isinstance(job_id, bool)
            or not isinstance(job_id, int)
            or job_id <= 0
        ):
            raise ValueError(
                "job_id must be a positive integer or None."
            )

    if not isinstance(full_text, str):
        raise ValueError(
            "full_text must be a string."
        )

    if not isinstance(commit, bool):
        raise ValueError(
            "commit must be a boolean."
        )

    for field_name, value in (
        ("language", language),
        ("engine", engine),
        ("model_name", model_name),
        ("model_version", model_version),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{field_name} must be a non-empty string."
            )

    duration = _validate_non_negative_number(
        audio_duration,
        "audio_duration",
    )

    if not isinstance(words, Sequence) or isinstance(
        words,
        (str, bytes),
    ):
        raise ValueError(
            "words must be a sequence of word records."
        )

    prepared_words = []
    used_indices = set()

    for position, item in enumerate(words):

        if not isinstance(item, Mapping):
            raise ValueError(
                f"Word record at position {position} "
                "must be a mapping."
            )

        word = item.get("word")

        if not isinstance(word, str) or not word.strip():
            raise ValueError(
                f"Word at position {position} must not be empty."
            )

        word_index = item.get(
            "word_index",
            position,
        )

        if (
            isinstance(word_index, bool)
            or not isinstance(word_index, int)
            or word_index < 0
        ):
            raise ValueError(
                f"Invalid word_index at position {position}."
            )

        if word_index in used_indices:
            raise ValueError(
                f"Duplicate word_index: {word_index}."
            )

        used_indices.add(word_index)

        start_time = _validate_non_negative_number(
            item.get("start_time"),
            f"words[{position}].start_time",
        )

        end_time = _validate_non_negative_number(
            item.get("end_time"),
            f"words[{position}].end_time",
        )

        if end_time < start_time:
            raise ValueError(
                f"Word at position {position} ends before it starts."
            )

        is_uncertain = item.get(
            "is_uncertain",
            False,
        )

        if not isinstance(is_uncertain, bool):
            raise ValueError(
                f"is_uncertain at position {position} "
                "must be boolean."
            )

        uncertainty_reason = item.get(
            "uncertainty_reason"
        )

        if uncertainty_reason is not None:
            if not isinstance(uncertainty_reason, str):
                raise ValueError(
                    f"uncertainty_reason at position {position} "
                    "must be a string or None."
                )

        chunk_index = item.get("chunk_index")

        if chunk_index is not None:
            if (
                isinstance(chunk_index, bool)
                or not isinstance(chunk_index, int)
                or chunk_index < 1
            ):
                raise ValueError(
                    f"Invalid chunk_index at position {position}."
                )

        prepared_words.append(
            {
                "word_index": word_index,
                "word": word,
                "start_time": start_time,
                "end_time": end_time,
                "is_uncertain": is_uncertain,
                "uncertainty_reason": uncertainty_reason,
                "chunk_index": chunk_index,
            }
        )

    transcript = OriginalTranscript(
        project_id=project_id,
        job_id=job_id,
        language=language,
        engine=engine,
        model_name=model_name,
        model_version=model_version,
        audio_duration=duration,
        full_text=full_text,
        status="completed",
    )

    try:

        session.add(transcript)
        session.flush()

        transcript_words = [
            TranscriptWord(
                transcript_id=transcript.id,
                **word_data,
            )
            for word_data in prepared_words
        ]

        session.add_all(transcript_words)
        session.flush()

        if commit:
            session.commit()
            session.refresh(transcript)

        return transcript

    except Exception:
        session.rollback()
        raise
