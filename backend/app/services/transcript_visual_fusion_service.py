
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from app.database import engine
from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord
from app.services.storage_service import get_project_directory


DEFAULT_SEGMENT_SECONDS = 5.0
DEFAULT_SCENE_WINDOW_SECONDS = 2.0


def _load_visual_report(project_id: int) -> dict[str, Any]:
    report_path = (
        get_project_directory(project_id)
        / "analysis"
        / "results"
        / "visual_analysis.json"
    )

    if not report_path.is_file():
        raise FileNotFoundError(
            f"Visual analysis report not found: {report_path}"
        )

    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(
            f"Could not read visual analysis report: {exc}"
        ) from exc

    if report.get("project_id") != project_id:
        raise ValueError("Visual report project ID does not match.")

    return report


def _validate_timestamp(value: Any, field_name: str) -> float:
    try:
        timestamp = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be numeric.")

    if not math.isfinite(timestamp) or timestamp < 0:
        raise ValueError(f"{field_name} must be finite and non-negative.")

    return timestamp


def _build_segments(
    words: list[dict[str, Any]],
    scenes: list[dict[str, Any]],
    frames: list[dict[str, Any]],
    duration: float,
    segment_seconds: float,
    scene_window_seconds: float,
) -> list[dict[str, Any]]:
    segments = []
    segment_count = math.ceil(duration / segment_seconds)

    for index in range(segment_count):
        start = index * segment_seconds
        end = min(start + segment_seconds, duration)

        segment_words = [
            word for word in words
    if start <= word["start_time"] < end
        ]

        segment_scenes = [
            scene for scene in scenes
            if start <= scene["timestamp_seconds"] < end
        ]

        nearby_scenes = [
            scene for scene in scenes
            if (
                start - scene_window_seconds
                <= scene["timestamp_seconds"]
                < end + scene_window_seconds
            )
        ]

        segment_frames = [
            frame for frame in frames
            if start <= frame["timestamp_seconds"] < end
        ]

        transcript_text = " ".join(
            word["word"] for word in segment_words
        )

        uncertain_count = sum(
            1 for word in segment_words if word["is_uncertain"]
        )

        segments.append({
            "segment_index": index,
            "start_time": round(start, 3),
            "end_time": round(end, 3),
            "transcript": transcript_text,
            "word_count": len(segment_words),
            "uncertain_word_count": uncertain_count,
            "has_uncertain_words": uncertain_count > 0,
            "visual_evidence": {
                "scene_changes": segment_scenes,
                "nearby_scene_changes": nearby_scenes,
                "sampled_frames": segment_frames,
                "scene_change_count": len(segment_scenes),
                "sampled_frame_count": len(segment_frames),
            },
        })

    return segments


def fuse_transcript_and_visual(
    project_id: int,
    segment_seconds: float = DEFAULT_SEGMENT_SECONDS,
    scene_window_seconds: float = DEFAULT_SCENE_WINDOW_SECONDS,
) -> dict[str, Any]:
    """
    Combine immutable transcript words with existing visual analysis.

    The original transcript and visual report are read-only.
    The combined result is written to a separate JSON report.
    """

    if (
        isinstance(project_id, bool)
        or not isinstance(project_id, int)
        or project_id <= 0
    ):
        raise ValueError("project_id must be a positive integer.")

    if (
        not math.isfinite(segment_seconds)
        or segment_seconds <= 0
    ):
        raise ValueError("segment_seconds must be greater than zero.")

    if (
        not math.isfinite(scene_window_seconds)
        or scene_window_seconds < 0
    ):
        raise ValueError("scene_window_seconds cannot be negative.")

    visual_report = _load_visual_report(project_id)

    video_duration = _validate_timestamp(
        visual_report["video"]["duration_seconds"],
        "video duration",
    )

    scenes = []
    for scene in visual_report.get("scene_changes", []):
        timestamp = _validate_timestamp(
            scene.get("timestamp_seconds"),
            "scene timestamp",
        )

        if timestamp <= video_duration:
            scenes.append({
                "timestamp_seconds": timestamp,
                "scene_change_score": float(
                    scene.get("scene_change_score", 0)
                ),
            })

    frames = []
    for frame in visual_report.get("sampled_frames", []):
        timestamp = _validate_timestamp(
            frame.get("timestamp_seconds"),
            "frame timestamp",
        )

        if timestamp < video_duration:
            frames.append({
                "timestamp_seconds": timestamp,
                "file_path": frame.get("file_path"),
            })

    with Session(engine) as session:
        transcript = session.exec(
            select(OriginalTranscript)
            .where(OriginalTranscript.project_id == project_id)
            .where(OriginalTranscript.status == "completed")
            .order_by(OriginalTranscript.id.desc())
        ).first()

        if transcript is None:
            raise RuntimeError(
                "No completed original transcript found for this project."
            )

        transcript_id = transcript.id
        transcript_duration = float(transcript.audio_duration or 0)
        language = transcript.language

        if not math.isfinite(transcript_duration) or transcript_duration <= 0:
            raise RuntimeError("Transcript duration is invalid.")

        if abs(transcript_duration - video_duration) > 2.0:
            raise RuntimeError(
                "Transcript and visual video durations differ by more than "
                "2 seconds. Fusion was stopped to avoid incorrect alignment."
            )

        database_words = session.exec(
            select(TranscriptWord)
            .where(TranscriptWord.transcript_id == transcript_id)
            .order_by(TranscriptWord.word_index)
        ).all()

        words = []
        for item in database_words:
            start = float(item.start_time)
            end = float(item.end_time)

            if (
                not math.isfinite(start)
                or not math.isfinite(end)
                or start < 0
                or end < start
            ):
                continue

            if start >= video_duration:
                continue

            words.append({
                "word_index": item.word_index,
                "word": item.word,
                "start_time": start,
                "end_time": min(end, video_duration),
                "is_uncertain": item.is_uncertain,
                "uncertainty_reason": item.uncertainty_reason,
            })

    segments = _build_segments(
        words=words,
        scenes=scenes,
        frames=frames,
        duration=video_duration,
        segment_seconds=segment_seconds,
        scene_window_seconds=scene_window_seconds,
    )

    analysis_directory = (
        get_project_directory(project_id) / "analysis" / "results"
    )
    analysis_directory.mkdir(parents=True, exist_ok=True)

    report_path = analysis_directory / "transcript_visual_fusion.json"

    result = {
        "project_id": project_id,
        "analysis_type": "offline_transcript_visual_fusion",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "transcript": {
            "transcript_id": transcript_id,
            "language": language,
            "duration_seconds": transcript_duration,
            "word_count": len(words),
        },
        "visual": {
            "duration_seconds": video_duration,
            "scene_change_count": len(scenes),
            "sampled_frame_count": len(frames),
        },
        "alignment": {
            "duration_difference_seconds": round(
                abs(transcript_duration - video_duration), 3
            ),
            "segment_seconds": segment_seconds,
            "scene_window_seconds": scene_window_seconds,
            "segment_count": len(segments),
        },
        "segments": segments,
    }

    report_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    result["report_path"] = str(report_path.resolve())

    return result
