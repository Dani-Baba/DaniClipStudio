
import json
import uuid
from typing import Any, Mapping, Optional, Sequence

from sqlmodel import Session

from app.models.original_transcript import OriginalTranscript
from app.models.caption_track import CaptionTrack


def _validate_caption_segments(
    segments: Sequence[Mapping[str, Any]],
) -> list:
    if not isinstance(segments, Sequence) or isinstance(
        segments, (str, bytes)
    ):
        raise ValueError("Caption segments must be a sequence.")

    validated = []
    seen_ids = set()

    for index, segment in enumerate(segments):
        if not isinstance(segment, Mapping):
            raise ValueError(
                f"Caption segment {index} must be a mapping."
            )

        caption_id = segment.get("id", f"caption_{index + 1}")
        text = segment.get("text")

        if not isinstance(caption_id, str) or not caption_id.strip():
            raise ValueError(
                f"Caption ID at index {index} must be non-empty."
            )

        if caption_id in seen_ids:
            raise ValueError(
                f"Duplicate caption ID: {caption_id}"
            )

        seen_ids.add(caption_id)

        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"Caption text at index {index} must be non-empty."
            )

        try:
            start_time = float(segment["start_time"])
            end_time = float(segment["end_time"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(
                f"Caption segment {index} has invalid timestamps."
            )

        if (
            start_time < 0
            or end_time <= start_time
        ):
            raise ValueError(
                f"Caption segment {index} has an invalid time range."
            )

        source_word_ids = segment.get("source_word_ids", [])

        if not isinstance(source_word_ids, list):
            raise ValueError(
                f"source_word_ids at index {index} must be a list."
            )

        is_edited = segment.get("is_edited", False)
        is_added = segment.get("is_added", False)

        if not isinstance(is_edited, bool) or not isinstance(
            is_added, bool
        ):
            raise ValueError(
                f"Caption edit flags at index {index} must be boolean."
            )

        validated.append(
            {
                "id": caption_id,
                "text": text,
                "start_time": start_time,
                "end_time": end_time,
                "source_word_ids": source_word_ids,
                "is_edited": is_edited,
                "is_added": is_added,
            }
        )

    return validated


def _load_track_segments(track: CaptionTrack) -> list:
    try:
        segments = json.loads(track.caption_data)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Caption track data is invalid.") from exc

    return _validate_caption_segments(segments)


def _save_track_segments(
    session: Session,
    track: CaptionTrack,
    segments: list,
) -> CaptionTrack:
    validated = _validate_caption_segments(segments)

    try:
        track.caption_data = json.dumps(
            validated,
            ensure_ascii=False,
        )
        track.revision += 1

        session.add(track)
        session.commit()
        session.refresh(track)

        return track

    except Exception:
        session.rollback()
        raise


def create_caption_track(
    session: Session,
    *,
    project_id: int,
    transcript_id: int,
    segments: Sequence[Mapping[str, Any]],
    language: str = "en",
    track_name: str = "Default Captions",
    style_data: Optional[Mapping[str, Any]] = None,
) -> CaptionTrack:
    """Create a separate editable caption track."""

    if (
        not isinstance(project_id, int)
        or isinstance(project_id, bool)
        or project_id <= 0
        or not isinstance(transcript_id, int)
        or isinstance(transcript_id, bool)
        or transcript_id <= 0
    ):
        raise ValueError(
            "project_id and transcript_id must be positive integers."
        )

    if not isinstance(language, str) or not language.strip():
        raise ValueError("language must be a non-empty string.")

    if not isinstance(track_name, str) or not track_name.strip():
        raise ValueError("track_name must be a non-empty string.")

    if style_data is None:
        style_data = {}

    if not isinstance(style_data, Mapping):
        raise ValueError("style_data must be a mapping.")

    transcript = session.get(OriginalTranscript, transcript_id)

    if transcript is None:
        raise ValueError("Original transcript was not found.")

    if transcript.project_id != project_id:
        raise ValueError(
            "Transcript does not belong to the specified project."
        )

    validated_segments = _validate_caption_segments(segments)

    track = CaptionTrack(
        project_id=project_id,
        transcript_id=transcript_id,
        language=language,
        track_name=track_name,
        caption_data=json.dumps(
            validated_segments,
            ensure_ascii=False,
        ),
        style_data=json.dumps(
            dict(style_data),
            ensure_ascii=False,
        ),
        revision=1,
    )

    try:
        session.add(track)
        session.commit()
        session.refresh(track)
        return track

    except Exception:
        session.rollback()
        raise


def update_caption_track(
    session: Session,
    *,
    track_id: int,
    segments: Sequence[Mapping[str, Any]],
    style_data: Optional[Mapping[str, Any]] = None,
) -> CaptionTrack:
    """Replace caption segments and optionally update style."""

    if not isinstance(track_id, int) or isinstance(track_id, bool) or track_id <= 0:
        raise ValueError("track_id must be a positive integer.")

    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise ValueError("Caption track was not found.")

    validated_segments = _validate_caption_segments(segments)

    if style_data is not None:
        if not isinstance(style_data, Mapping):
            raise ValueError("style_data must be a mapping.")

    try:
        track.caption_data = json.dumps(
            validated_segments,
            ensure_ascii=False,
        )

        if style_data is not None:
            track.style_data = json.dumps(
                dict(style_data),
                ensure_ascii=False,
            )

        track.revision += 1

        session.add(track)
        session.commit()
        session.refresh(track)

        return track

    except Exception:
        session.rollback()
        raise


def edit_caption_segment(
    session: Session,
    *,
    track_id: int,
    caption_id: str,
    text: Optional[str] = None,
    start_time: Optional[float] = None,
    end_time: Optional[float] = None,
) -> CaptionTrack:
    """Edit one caption's text or timing."""

    if not isinstance(caption_id, str) or not caption_id.strip():
        raise ValueError("caption_id must be non-empty.")

    if text is None and start_time is None and end_time is None:
        raise ValueError("At least one caption field must be changed.")

    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise ValueError("Caption track was not found.")

    segments = _load_track_segments(track)

    target = next(
        (item for item in segments if item["id"] == caption_id),
        None,
    )

    if target is None:
        raise ValueError("Caption segment was not found.")

    if text is not None:
        target["text"] = text
        target["is_edited"] = True

    if start_time is not None:
        target["start_time"] = start_time

    if end_time is not None:
        target["end_time"] = end_time

    target["is_edited"] = True

    return _save_track_segments(session, track, segments)


def add_caption_segment(
    session: Session,
    *,
    track_id: int,
    text: str,
    start_time: float,
    end_time: float,
) -> CaptionTrack:
    """Add a new user-created caption segment."""

    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise ValueError("Caption track was not found.")

    segments = _load_track_segments(track)

    new_segment = {
        "id": f"caption_{uuid.uuid4().hex}",
        "text": text,
        "start_time": start_time,
        "end_time": end_time,
        "source_word_ids": [],
        "is_edited": False,
        "is_added": True,
    }

    segments.append(new_segment)
    segments.sort(key=lambda item: item["start_time"])

    return _save_track_segments(session, track, segments)


def delete_caption_segment(
    session: Session,
    *,
    track_id: int,
    caption_id: str,
) -> CaptionTrack:
    """Delete one caption without touching the original transcript."""

    if not isinstance(caption_id, str) or not caption_id.strip():
        raise ValueError("caption_id must be non-empty.")

    track = session.get(CaptionTrack, track_id)

    if track is None:
        raise ValueError("Caption track was not found.")

    segments = _load_track_segments(track)

    remaining = [
        item for item in segments
        if item["id"] != caption_id
    ]

    if len(remaining) == len(segments):
        raise ValueError("Caption segment was not found.")

    return _save_track_segments(session, track, remaining)


def get_caption_track(
    session: Session,
    track_id: int,
) -> Optional[dict]:
    """Retrieve a caption track with decoded JSON data."""

    track = session.get(CaptionTrack, track_id)

    if track is None:
        return None

    return {
        "id": track.id,
        "project_id": track.project_id,
        "transcript_id": track.transcript_id,
        "language": track.language,
        "track_name": track.track_name,
        "captions": _load_track_segments(track),
        "style": json.loads(track.style_data),
        "revision": track.revision,
        "created_at": track.created_at,
        "updated_at": track.updated_at,
    }
