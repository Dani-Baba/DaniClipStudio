
import json
import math
import re
from datetime import datetime, timezone
from typing import Any

from sqlmodel import Session, select

from app.database import engine
from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord
from app.services.storage_service import get_project_directory


DEFAULT_MIN_DURATION = 15.0
DEFAULT_MAX_DURATION = 30.0
DEFAULT_STEP_SECONDS = 5.0

DIALOGUE_WEIGHT = 0.85
VISUAL_WEIGHT = 0.15

OVERLAP_THRESHOLD = 0.70
VISUAL_OVERLAP_THRESHOLD = 0.65

SENTENCE_BOUNDARY_TOLERANCE_SECONDS = 5.0
WORD_BOUNDARY_MATCH_TOLERANCE_SECONDS = 0.05

SENTENCE_END_PATTERN = re.compile(r"""[.!?]["')\]]*$""")

HUMOR_PHRASES = {
    "that's hilarious",
    "this is hilarious",
    "that's funny",
    "this is funny",
    "i'm laughing",
    "i am laughing",
    "cracking me up",
    "made me laugh",
    "what a joke",
    "that was a joke",
}

HUMOR_TERMS = {
    "hilarious",
    "funny",
    "laughing",
    "laugh",
    "joke",
}

SURPRISE_PHRASES = {
    "no way",
    "oh my god",
    "what happened",
    "what is happening",
    "what is going on",
    "i can't believe",
    "unbelievable",
    "are you serious",
    "you've got to be kidding",
    "what the hell",
}

SURPRISE_TERMS = {
    "wait",
    "suddenly",
    "seriously",
    "really",
}

HOOK_PHRASES = {
    "you know what",
    "here is the thing",
    "the problem is",
    "look at this",
    "guess what",
    "what happened next",
    "i can't believe",
    "wait until you see",
    "you won't believe",
    "this is where",
}


def _load_fusion_report(project_id: int) -> dict[str, Any]:
    path = (
        get_project_directory(project_id)
        / "analysis"
        / "results"
        / "transcript_visual_fusion.json"
    )

    if not path.is_file():
        raise FileNotFoundError(
            f"Transcript-visual fusion report not found: {path}"
        )

    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            f"Could not read fusion report: {exc}"
        ) from exc

    if report.get("project_id") != project_id:
        raise ValueError(
            "Fusion report project ID does not match."
        )

    return report


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return default

    return result if math.isfinite(result) else default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _normalise_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _find_matches(text: str, phrases: set[str]) -> list[str]:
    matches = []

    for phrase in phrases:
        pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"

        if re.search(pattern, text):
            matches.append(phrase)

    return sorted(matches)


def _load_transcript_words(
    project_id: int,
    transcript_id: Any,
    video_duration: float,
) -> list[dict[str, Any]]:
    transcript_id = _safe_int(transcript_id, -1)

    if transcript_id <= 0:
        return []

    with Session(engine) as session:
        transcript = session.exec(
            select(OriginalTranscript)
            .where(OriginalTranscript.id == transcript_id)
            .where(OriginalTranscript.project_id == project_id)
            .where(OriginalTranscript.status == "completed")
        ).first()

        if transcript is None:
            raise RuntimeError(
                "The original transcript referenced by the fusion "
                "report could not be found or is not completed."
            )

        database_words = session.exec(
            select(TranscriptWord)
            .where(TranscriptWord.transcript_id == transcript_id)
            .order_by(TranscriptWord.word_index)
        ).all()

        words = []

        for item in database_words:
            word = str(item.word or "").strip()
            start = _safe_float(item.start_time, -1.0)
            end = _safe_float(item.end_time, -1.0)

            if (
                not word
                or start < 0
                or end <= start
                or start >= video_duration
            ):
                continue

            words.append({
                "word_index": _safe_int(item.word_index),
                "word": word,
                "start_time": start,
                "end_time": min(end, video_duration),
                "is_uncertain": bool(item.is_uncertain),
            })

    return words


def _build_sentence_boundaries(
    words: list[dict[str, Any]],
) -> tuple[list[float], list[float]]:
    sentence_starts = []
    sentence_ends = []

    if not words:
        return sentence_starts, sentence_ends

    sentence_starts.append(
        _safe_float(words[0].get("start_time"))
    )

    for index, word in enumerate(words):
        token = str(word.get("word", "")).strip()

        if not SENTENCE_END_PATTERN.search(token):
            continue

        sentence_ends.append(
            _safe_float(word.get("end_time"))
        )

        next_index = index + 1

        if next_index < len(words):
            sentence_starts.append(
                _safe_float(words[next_index].get("start_time"))
            )

    sentence_starts = sorted({
        round(value, 3)
        for value in sentence_starts
        if value >= 0
    })

    sentence_ends = sorted({
        round(value, 3)
        for value in sentence_ends
        if value > 0
    })

    return sentence_starts, sentence_ends


def _is_boundary_match(
    value: float,
    boundaries: list[float],
) -> bool:
    return any(
        abs(value - boundary)
        <= WORD_BOUNDARY_MATCH_TOLERANCE_SECONDS
        for boundary in boundaries
    )


def _select_sentence_aligned_range(
    original_start: float,
    original_end: float,
    sentence_starts: list[float],
    sentence_ends: list[float],
    video_duration: float,
    min_duration: float,
    max_duration: float,
) -> dict[str, Any] | None:
    tolerance = SENTENCE_BOUNDARY_TOLERANCE_SECONDS

    possible_starts = [
        value
        for value in sentence_starts
        if (
            0 <= value <= video_duration
            and abs(value - original_start) <= tolerance
        )
    ]

    possible_ends = [
        value
        for value in sentence_ends
        if (
            0 < value <= video_duration
            and abs(value - original_end) <= tolerance
        )
    ]

    best_range = None
    best_cost = None

    original_duration = original_end - original_start

    for start in possible_starts:
        for end in possible_ends:
            duration = end - start

            if not (
                min_duration <= duration <= max_duration
            ):
                continue

            if end <= start:
                continue

            total_shift = (
                abs(start - original_start)
                + abs(end - original_end)
            )

            duration_shift = abs(
                duration - original_duration
            )

            cost = (
                round(total_shift, 6),
                round(duration_shift, 6),
                start,
                -end,
            )

            if best_cost is None or cost < best_cost:
                best_cost = cost
                best_range = {
                    "start_time": start,
                    "end_time": end,
                    "status": "sentence_aligned",
                }

    return best_range


def _words_in_range(
    words: list[dict[str, Any]],
    start: float,
    end: float,
) -> list[dict[str, Any]]:
    return [
        word
        for word in words
        if (
            _safe_float(word.get("start_time")) < end
            and _safe_float(word.get("end_time")) > start
        )
    ]


def _select_word_aligned_range(
    original_start: float,
    original_end: float,
    words: list[dict[str, Any]],
    min_duration: float,
    max_duration: float,
) -> dict[str, Any] | None:
    tolerance = WORD_BOUNDARY_MATCH_TOLERANCE_SECONDS

    # Allow a very small timestamp tolerance at either edge.
    # This handles ASR timings such as 25.04 for a 25.00 boundary.
    eligible_words = [
        word
        for word in words
        if (
            _safe_float(word.get("start_time"))
            >= original_start - tolerance
            and _safe_float(word.get("end_time"))
            <= original_end + tolerance
            and _safe_float(word.get("end_time")) > original_start
            and _safe_float(word.get("start_time")) < original_end
        )
    ]

    if not eligible_words:
        return None

    start = _safe_float(
        eligible_words[0].get("start_time")
    )

    end = _safe_float(
        eligible_words[-1].get("end_time")
    )

    duration = end - start

    if not (
        min_duration <= duration <= max_duration
    ):
        return None

    if start < 0 or end <= start:
        return None

    return {
        "start_time": start,
        "end_time": end,
        "status": "word_aligned_fallback",
    }


def _select_candidate_range(
    original_start: float,
    original_end: float,
    words: list[dict[str, Any]],
    sentence_starts: list[float],
    sentence_ends: list[float],
    video_duration: float,
    min_duration: float,
    max_duration: float,
) -> dict[str, Any]:
    sentence_range = _select_sentence_aligned_range(
        original_start=original_start,
        original_end=original_end,
        sentence_starts=sentence_starts,
        sentence_ends=sentence_ends,
        video_duration=video_duration,
        min_duration=min_duration,
        max_duration=max_duration,
    )

    selected = sentence_range

    if selected is None:
        selected = _select_word_aligned_range(
            original_start=original_start,
            original_end=original_end,
            words=words,
            min_duration=min_duration,
            max_duration=max_duration,
        )

    if selected is None:
        selected = {
            "start_time": original_start,
            "end_time": original_end,
            "status": "original_segment_fallback",
        }

    start = selected["start_time"]
    end = selected["end_time"]

    return {
        **selected,
        "start_adjustment_seconds": round(
            start - original_start,
            3,
        ),
        "end_adjustment_seconds": round(
            end - original_end,
            3,
        ),
    }


def _analyse_dialogue(
    text: str,
    word_count: int,
) -> dict[str, Any]:
    normalised = _normalise_text(text)
    words = re.findall(r"\b[\w']+\b", normalised)

    if not words:
        return {
            "score": 0.0,
            "signals": [],
            "word_count": 0,
        }

    score = 0.0
    signals = []

    humor_phrases = _find_matches(
        normalised,
        HUMOR_PHRASES,
    )

    humor_terms = _find_matches(
        normalised,
        HUMOR_TERMS,
    )

    if humor_phrases:
        points = min(18.0, len(humor_phrases) * 9.0)
        score += points

        signals.append({
            "type": "specific_humor_phrases",
            "evidence": humor_phrases,
            "points": points,
        })

    elif humor_terms:
        points = min(10.0, len(humor_terms) * 5.0)
        score += points

        signals.append({
            "type": "humor_language",
            "evidence": humor_terms,
            "points": points,
        })

    surprise_phrases = _find_matches(
        normalised,
        SURPRISE_PHRASES,
    )

    surprise_terms = _find_matches(
        normalised,
        SURPRISE_TERMS,
    )

    if surprise_phrases:
        points = min(14.0, len(surprise_phrases) * 7.0)
        score += points

        signals.append({
            "type": "surprise_phrases",
            "evidence": surprise_phrases,
            "points": points,
        })

    elif surprise_terms:
        points = min(8.0, len(surprise_terms) * 4.0)
        score += points

        signals.append({
            "type": "surprise_language",
            "evidence": surprise_terms,
            "points": points,
        })

    hook_matches = _find_matches(
        normalised,
        HOOK_PHRASES,
    )

    if hook_matches:
        points = min(18.0, len(hook_matches) * 9.0)
        score += points

        signals.append({
            "type": "hook_phrases",
            "evidence": hook_matches,
            "points": points,
        })

    question_count = text.count("?")
    exclamation_count = text.count("!")

    if question_count:
        points = min(6.0, question_count * 2.0)
        score += points

        signals.append({
            "type": "questions",
            "count": question_count,
            "points": points,
        })

    if exclamation_count:
        points = min(4.0, exclamation_count * 2.0)
        score += points

        signals.append({
            "type": "exclamations",
            "count": exclamation_count,
            "points": points,
        })

    unique_ratio = len(set(words)) / max(1, len(words))

    if len(words) >= 15 and unique_ratio < 0.55:
        score += 2.0

        signals.append({
            "type": "repeated_language",
            "unique_word_ratio": round(unique_ratio, 2),
            "points": 2.0,
        })

    if word_count >= 25:
        score += 3.0

        signals.append({
            "type": "active_dialogue",
            "word_count": word_count,
            "points": 3.0,
        })

    return {
        "score": min(70.0, round(score, 2)),
        "signals": signals,
        "word_count": len(words),
    }


def _analyse_visual(
    segments: list[dict[str, Any]],
) -> dict[str, Any]:
    scene_count = 0
    scene_scores = []
    frame_count = 0

    for segment in segments:
        visual = segment.get("visual_evidence", {})

        if not isinstance(visual, dict):
            continue

        scene_count += max(
            0,
            _safe_int(visual.get("scene_change_count", 0)),
        )

        frame_count += max(
            0,
            _safe_int(visual.get("sampled_frame_count", 0)),
        )

        for scene in visual.get("scene_changes", []):
            if isinstance(scene, dict):
                scene_scores.append(
                    _safe_float(
                        scene.get("scene_change_score")
                    )
                )

    score = 0.0
    signals = []

    if scene_count:
        points = min(18.0, scene_count * 4.0)
        score += points

        signals.append({
            "type": "scene_changes",
            "count": scene_count,
            "points": points,
        })

    strong_scenes = sum(
        1 for value in scene_scores if value >= 20.0
    )

    if strong_scenes:
        points = min(12.0, strong_scenes * 4.0)
        score += points

        signals.append({
            "type": "strong_scene_changes",
            "count": strong_scenes,
            "points": points,
        })

    if frame_count:
        signals.append({
            "type": "visual_frame_coverage",
            "sampled_frame_count": frame_count,
        })

    return {
        "score": min(30.0, round(score, 2)),
        "signals": signals,
        "scene_change_count": scene_count,
        "sampled_frame_count": frame_count,
    }


def _build_candidate(
    segments: list[dict[str, Any]],
    video_duration: float,
    transcript_words: list[dict[str, Any]],
    sentence_starts: list[float],
    sentence_ends: list[float],
    min_duration: float,
    max_duration: float,
) -> dict[str, Any]:
    original_start = max(
        0.0,
        _safe_float(segments[0].get("start_time")),
    )

    original_end = min(
        video_duration,
        _safe_float(segments[-1].get("end_time")),
    )

    alignment = _select_candidate_range(
        original_start=original_start,
        original_end=original_end,
        words=transcript_words,
        sentence_starts=sentence_starts,
        sentence_ends=sentence_ends,
        video_duration=video_duration,
        min_duration=min_duration,
        max_duration=max_duration,
    )

    start = alignment["start_time"]
    end = alignment["end_time"]

    selected_words = _words_in_range(
        transcript_words,
        start,
        end,
    )

    if selected_words:
        transcript_text = " ".join(
            word["word"]
            for word in selected_words
        )

        word_count = len(selected_words)

        uncertain_word_count = sum(
            1
            for word in selected_words
            if word.get("is_uncertain")
        )

        dialogue_source = "original_word_timestamps"

        first_word = selected_words[0]
        last_word = selected_words[-1]

        first_word_start = _safe_float(
            first_word.get("start_time")
        )

        last_word_end = _safe_float(
            last_word.get("end_time")
        )

        start_is_sentence_boundary = _is_boundary_match(
            first_word_start,
            sentence_starts,
        )

        end_is_sentence_boundary = _is_boundary_match(
            last_word_end,
            sentence_ends,
        )

        opening_context_status = (
            "sentence_start"
            if start_is_sentence_boundary
            else "possible_mid_sentence"
        )

        ending_context_status = (
            "sentence_end"
            if end_is_sentence_boundary
            else "possible_mid_sentence"
        )

        leading_silence_remaining = max(
            0.0,
            first_word_start - start,
        )

        trailing_silence_remaining = max(
            0.0,
            end - last_word_end,
        )

    else:
        text_parts = [
            segment.get("transcript", "").strip()
            for segment in segments
            if isinstance(segment.get("transcript", ""), str)
            and segment.get("transcript", "").strip()
        ]

        transcript_text = " ".join(text_parts)

        word_count = sum(
            max(0, _safe_int(segment.get("word_count", 0)))
            for segment in segments
        )

        uncertain_word_count = sum(
            max(
                0,
                _safe_int(segment.get("uncertain_word_count", 0)),
            )
            for segment in segments
        )

        dialogue_source = "fusion_segment_fallback"

        start_is_sentence_boundary = False
        end_is_sentence_boundary = False

        opening_context_status = "unknown_no_word_timestamps"
        ending_context_status = "unknown_no_word_timestamps"

        leading_silence_remaining = None
        trailing_silence_remaining = None

    overlapping_segments = [
        segment
        for segment in segments
        if (
            _safe_float(segment.get("start_time")) < end
            and _safe_float(segment.get("end_time")) > start
        )
    ]

    dialogue = _analyse_dialogue(
        transcript_text,
        word_count,
    )

    visual = _analyse_visual(overlapping_segments)

    dialogue_score = dialogue["score"]
    visual_score = visual["score"]

    weighted_dialogue = (
        dialogue_score / 70.0
    ) * DIALOGUE_WEIGHT * 100.0

    weighted_visual = (
        visual_score / 30.0
    ) * VISUAL_WEIGHT * 100.0

    total_score = min(
        100.0,
        weighted_dialogue + weighted_visual,
    )

    if dialogue_score > 0:
        candidate_type = "dialogue_supported"
    elif visual_score > 0:
        candidate_type = "visual_supported"
    else:
        candidate_type = "low_evidence"

    reasons = []

    for signal in dialogue["signals"]:
        reasons.append(
            signal["type"].replace("_", " ").title()
        )

    for signal in visual["signals"]:
        if signal["type"] != "visual_frame_coverage":
            reasons.append(
                signal["type"].replace("_", " ").title()
            )

    context_warnings = []

    if opening_context_status == "possible_mid_sentence":
        context_warnings.append(
            "possible_mid_sentence_opening"
        )

    if ending_context_status == "possible_mid_sentence":
        context_warnings.append(
            "possible_mid_sentence_ending"
        )

    if uncertain_word_count:
        context_warnings.append(
            "contains_uncertain_transcript_words"
        )

    leading_silence_trimmed = max(
        0.0,
        start - original_start,
    )

    trailing_silence_trimmed = max(
        0.0,
        original_end - end,
    )

    return {
        "start_time": round(start, 3),
        "end_time": round(end, 3),
        "duration_seconds": round(end - start, 3),
        "original_start_time": round(original_start, 3),
        "original_end_time": round(original_end, 3),
        "score": round(total_score, 2),
        "dialogue_score": dialogue_score,
        "visual_score": visual_score,
        "weighted_dialogue_score": round(
            weighted_dialogue,
            2,
        ),
        "weighted_visual_score": round(
            weighted_visual,
            2,
        ),
        "candidate_type": candidate_type,
        "transcript_excerpt": transcript_text,
        "word_count": word_count,
        "uncertain_word_count": uncertain_word_count,
        "dialogue_source": dialogue_source,
        "boundary_alignment": {
            "status": alignment["status"],
            "start_adjustment_seconds": alignment[
                "start_adjustment_seconds"
            ],
            "end_adjustment_seconds": alignment[
                "end_adjustment_seconds"
            ],
            "tolerance_seconds": (
                SENTENCE_BOUNDARY_TOLERANCE_SECONDS
            ),
            "word_boundary_tolerance_seconds": (
                WORD_BOUNDARY_MATCH_TOLERANCE_SECONDS
            ),
        },
        "context_quality": {
            "opening_status": opening_context_status,
            "ending_status": ending_context_status,
            "start_is_sentence_boundary": (
                start_is_sentence_boundary
            ),
            "end_is_sentence_boundary": (
                end_is_sentence_boundary
            ),
            "leading_silence_trimmed_seconds": round(
                leading_silence_trimmed,
                3,
            ),
            "trailing_silence_trimmed_seconds": round(
                trailing_silence_trimmed,
                3,
            ),
            "leading_silence_remaining_seconds": (
                round(leading_silence_remaining, 3)
                if leading_silence_remaining is not None
                else None
            ),
            "trailing_silence_remaining_seconds": (
                round(trailing_silence_remaining, 3)
                if trailing_silence_remaining is not None
                else None
            ),
            "warnings": context_warnings,
        },
        "scene_change_count": visual["scene_change_count"],
        "sampled_frame_count": visual["sampled_frame_count"],
        "reasons": reasons,
        "evidence": {
            "dialogue": dialogue["signals"],
            "visual": visual["signals"],
        },
    }


def _deduplicate_candidates(
    candidates: list[dict[str, Any]],
    overlap_threshold: float = OVERLAP_THRESHOLD,
) -> list[dict[str, Any]]:
    selected = []

    candidates_by_score = sorted(
        candidates,
        key=lambda item: (
            item["score"],
            item["weighted_dialogue_score"],
        ),
        reverse=True,
    )

    for candidate in candidates_by_score:
        overlaps = False

        for existing in selected:
            intersection = max(
                0.0,
                min(
                    candidate["end_time"],
                    existing["end_time"],
                )
                - max(
                    candidate["start_time"],
                    existing["start_time"],
                ),
            )

            shorter_duration = min(
                candidate["duration_seconds"],
                existing["duration_seconds"],
            )

            if shorter_duration <= 0:
                continue

            overlap_ratio = intersection / shorter_duration

            if overlap_ratio >= overlap_threshold:
                overlaps = True
                break

        if not overlaps:
            selected.append(candidate)

    return selected


def detect_viral_moments(
    project_id: int,
    min_duration: float = DEFAULT_MIN_DURATION,
    max_duration: float = DEFAULT_MAX_DURATION,
    step_seconds: float = DEFAULT_STEP_SECONDS,
) -> dict[str, Any]:

    if (
        isinstance(project_id, bool)
        or not isinstance(project_id, int)
        or project_id <= 0
    ):
        raise ValueError(
            "project_id must be a positive integer."
        )

    for name, value in (
        ("min_duration", min_duration),
        ("max_duration", max_duration),
        ("step_seconds", step_seconds),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(
                f"{name} must be greater than zero."
            )

    if min_duration > max_duration:
        raise ValueError(
            "min_duration cannot exceed max_duration."
        )

    report = _load_fusion_report(project_id)

    video_duration = _safe_float(
        report.get("visual", {}).get("duration_seconds")
    )

    if video_duration <= 0:
        raise RuntimeError(
            "Video duration is missing or invalid."
        )

    segments = report.get("segments", [])

    if not isinstance(segments, list) or not segments:
        raise RuntimeError(
            "Fusion report contains no valid segments."
        )

    transcript_id = report.get(
        "transcript",
        {},
    ).get("transcript_id")

    transcript_words = _load_transcript_words(
        project_id,
        transcript_id,
        video_duration,
    )

    sentence_starts, sentence_ends = (
        _build_sentence_boundaries(transcript_words)
    )

    valid_segments = []

    for segment in segments:
        if not isinstance(segment, dict):
            continue

        start = _safe_float(
            segment.get("start_time"),
            -1.0,
        )

        end = _safe_float(
            segment.get("end_time"),
            -1.0,
        )

        if (
            start < 0
            or end <= start
            or start >= video_duration
        ):
            continue

        valid_segments.append(segment)

    valid_segments.sort(
        key=lambda item: _safe_float(item.get("start_time"))
    )

    if not valid_segments:
        raise RuntimeError(
            "Fusion report contains no valid time segments."
        )

    candidates = []
    seen_ranges = set()

    next_start_time = _safe_float(
        valid_segments[0].get("start_time")
    )

    for first_index, first_segment in enumerate(valid_segments):
        start = _safe_float(
            first_segment.get("start_time")
        )

        if start + 0.001 < next_start_time:
            continue

        next_start_time = start + step_seconds

        for last_index in range(
            first_index,
            len(valid_segments),
        ):
            end = _safe_float(
                valid_segments[last_index].get("end_time")
            )

            duration = end - start

            if duration > max_duration:
                break

            if duration < min_duration:
                continue

            window = valid_segments[
                first_index:last_index + 1
            ]

            candidate = _build_candidate(
                segments=window,
                video_duration=video_duration,
                transcript_words=transcript_words,
                sentence_starts=sentence_starts,
                sentence_ends=sentence_ends,
                min_duration=min_duration,
                max_duration=max_duration,
            )

            if not (
                min_duration
                <= candidate["duration_seconds"]
                <= max_duration
            ):
                continue

            if candidate["candidate_type"] == "low_evidence":
                continue

            range_key = (
                candidate["start_time"],
                candidate["end_time"],
            )

            if range_key in seen_ranges:
                continue

            seen_ranges.add(range_key)
            candidates.append(candidate)

        if start >= video_duration:
            break

    dialogue_candidates = [
        item
        for item in candidates
        if item["candidate_type"] == "dialogue_supported"
    ]

    visual_supported_candidates = [
        item
        for item in candidates
        if item["candidate_type"] == "visual_supported"
    ]

    ranked = _deduplicate_candidates(
        dialogue_candidates,
        overlap_threshold=OVERLAP_THRESHOLD,
    )

    ranked.sort(
        key=lambda item: (
            item["score"],
            item["weighted_dialogue_score"],
        ),
        reverse=True,
    )

    for index, candidate in enumerate(ranked, start=1):
        candidate["rank"] = index

    visual_supported_ranked = _deduplicate_candidates(
        visual_supported_candidates,
        overlap_threshold=VISUAL_OVERLAP_THRESHOLD,
    )

    visual_supported_ranked.sort(
        key=lambda item: (
            item["score"],
            item["weighted_visual_score"],
        ),
        reverse=True,
    )

    for index, candidate in enumerate(
        visual_supported_ranked,
        start=1,
    ):
        candidate["rank"] = index

    all_ranked = ranked + visual_supported_ranked

    aligned_count = sum(
        1
        for item in all_ranked
        if item["boundary_alignment"]["status"]
        == "sentence_aligned"
    )

    word_aligned_count = sum(
        1
        for item in all_ranked
        if item["boundary_alignment"]["status"]
        == "word_aligned_fallback"
    )

    fallback_count = sum(
        1
        for item in all_ranked
        if item["boundary_alignment"]["status"]
        == "original_segment_fallback"
    )

    opening_warning_count = sum(
        1
        for item in all_ranked
        if item["context_quality"]["opening_status"]
        == "possible_mid_sentence"
    )

    ending_warning_count = sum(
        1
        for item in all_ranked
        if item["context_quality"]["ending_status"]
        == "possible_mid_sentence"
    )

    analysis_directory = (
        get_project_directory(project_id)
        / "analysis"
        / "results"
    )

    analysis_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path = (
        analysis_directory
        / "viral_moment_candidates.json"
    )

    result = {
        "project_id": project_id,
        "analysis_type": (
            "offline_dialogue_first_candidate_ranking"
        ),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "method": (
            "weighted_transcript_visual_heuristics"
        ),
        "video_duration_seconds": video_duration,
        "settings": {
            "min_duration_seconds": min_duration,
            "max_duration_seconds": max_duration,
            "step_seconds": step_seconds,
            "dialogue_weight": DIALOGUE_WEIGHT,
            "visual_weight": VISUAL_WEIGHT,
            "overlap_threshold": OVERLAP_THRESHOLD,
            "visual_overlap_threshold": VISUAL_OVERLAP_THRESHOLD,
            "sentence_boundary_alignment": True,
            "sentence_boundary_tolerance_seconds": (
                SENTENCE_BOUNDARY_TOLERANCE_SECONDS
            ),
            "word_boundary_trimming": True,
            "word_boundary_match_tolerance_seconds": (
                WORD_BOUNDARY_MATCH_TOLERANCE_SECONDS
            ),
            "transcript_word_count": len(transcript_words),
            "detected_sentence_start_count": len(
                sentence_starts
            ),
            "detected_sentence_end_count": len(
                sentence_ends
            ),
        },
        "boundary_alignment_summary": {
            "sentence_aligned_candidate_count": aligned_count,
            "word_aligned_candidate_count": word_aligned_count,
            "original_timing_fallback_count": fallback_count,
        },
        "context_quality_summary": {
            "possible_mid_sentence_opening_count": (
                opening_warning_count
            ),
            "possible_mid_sentence_ending_count": (
                ending_warning_count
            ),
        },
        "candidate_count_before_deduplication": len(candidates),
        "candidate_count": len(ranked),
        "candidates": ranked,
        "visual_supported_candidate_count": len(
            visual_supported_ranked
        ),
        "visual_supported_candidates": visual_supported_ranked,
        "visual_only_candidate_count": len(
            visual_supported_ranked
        ),
        "visual_only_candidates": visual_supported_ranked,
        "limitations": [
            "Scores are heuristic evidence scores, not predicted viral probabilities.",
            "Dialogue phrase matching does not establish actual humor or emotional meaning.",
            "Visual-supported candidates have visual scene-change evidence but may still contain transcript text.",
            "Scene changes are supporting evidence and do not establish engaging visual action.",
            "Sampled frames are not semantically understood.",
            "Sentence boundaries are inferred from punctuation in the original ASR word records.",
            "ASR punctuation may be inaccurate or missing.",
            "Word-aligned candidates do not necessarily begin or end at complete sentence boundaries.",
            "Context quality flags identify possible mid-sentence boundaries but do not establish grammatical completeness.",
            "Sentence alignment does not guarantee contextually ideal clips.",
            "Visual evidence is recalculated from fusion segments overlapping the adjusted candidate range.",
            "Human review is required before selecting clips.",
        ],
    }

    report_path.write_text(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    result["report_path"] = str(
        report_path.resolve()
    )

    return result
