
import json
import math
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from app.services.storage_service import get_chunks_directory


TARGET_SECONDS = 20.0
MIN_CHUNK_SECONDS = 15.0
MAX_CHUNK_SECONDS = 25.0

FRAME_SECONDS = 0.02
SILENCE_THRESHOLD_DB = -35.0
MIN_SILENCE_SECONDS = 0.30
PADDING_SECONDS = 0.10

EXPECTED_SAMPLE_RATE = 16000

MANIFEST_TIME_TOLERANCE = 0.00001
WAV_DURATION_TOLERANCE = 0.02


class AudioChunkingError(Exception):
    """Raised when audio chunk preparation fails."""


def _is_finite_number(value: Any) -> bool:
    """Return True only for finite numeric values, excluding booleans."""

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def find_silences(
    audio: np.ndarray,
    sample_rate: int,
) -> list[tuple[float, float]]:
    """Find sufficiently long silent regions in mono audio."""

    frame_size = int(FRAME_SECONDS * sample_rate)

    if frame_size < 1:
        raise AudioChunkingError("Invalid audio sample rate.")

    total_frames = len(audio) // frame_size

    if total_frames == 0:
        return []

    trimmed = audio[:total_frames * frame_size]
    frames = trimmed.reshape(total_frames, frame_size)

    rms = np.sqrt(
        np.mean(frames.astype(np.float64) ** 2, axis=1)
    )

    db = 20 * np.log10(np.maximum(rms, 1e-10))
    silent = db <= SILENCE_THRESHOLD_DB

    minimum_frames = int(
        MIN_SILENCE_SECONDS / FRAME_SECONDS
    )

    silences = []
    start = None

    for index, is_silent in enumerate(silent):
        if is_silent and start is None:
            start = index

        elif not is_silent and start is not None:
            if index - start >= minimum_frames:
                silences.append((
                    start * FRAME_SECONDS,
                    index * FRAME_SECONDS,
                ))

            start = None

    if start is not None:
        if total_frames - start >= minimum_frames:
            silences.append((
                start * FRAME_SECONDS,
                total_frames * FRAME_SECONDS,
            ))

    return silences


def create_boundaries(
    duration: float,
    silences: list[tuple[float, float]],
) -> list[float]:
    """Create chunk boundaries near silence regions."""

    if duration <= 0:
        raise AudioChunkingError(
            "Audio duration must be positive."
        )

    boundaries = [0.0]
    current = 0.0

    while duration - current > MAX_CHUNK_SECONDS:
        target = current + TARGET_SECONDS

        candidates = []

        for silence_start, silence_end in silences:
            midpoint = (silence_start + silence_end) / 2

            if (
                current + MIN_CHUNK_SECONDS
                <= midpoint
                <= min(current + MAX_CHUNK_SECONDS, duration)
            ):
                candidates.append(midpoint)

        if candidates:
            cut = min(
                candidates,
                key=lambda value: abs(value - target),
            )
        else:
            cut = min(target, duration)

        if cut <= current:
            raise AudioChunkingError(
                "Invalid chunk boundary detected."
            )

        boundaries.append(cut)
        current = cut

    boundaries.append(duration)

    return boundaries


def _remove_path(path: Path) -> None:
    """Remove a temporary file or directory safely."""

    if not path.exists():
        return

    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def _validate_chunk_manifest(
    manifest_path: Path,
    expected_project_id: int,
) -> dict[str, Any]:
    """Validate manifest structure and chunk timeline metadata."""

    if not manifest_path.is_file():
        raise AudioChunkingError(
            "Staged manifest was not created."
        )

    try:
        manifest_data = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AudioChunkingError(
            f"Staged manifest is unreadable or invalid JSON: {exc}"
        ) from exc

    if not isinstance(manifest_data, dict):
        raise AudioChunkingError(
            "Manifest root must be a JSON object."
        )

    project_id = manifest_data.get("project_id")

    if (
        isinstance(project_id, bool)
        or not isinstance(project_id, int)
        or project_id != expected_project_id
    ):
        raise AudioChunkingError(
            "Manifest project ID does not match the requested project."
        )

    sample_rate = manifest_data.get("sample_rate")

    if (
        isinstance(sample_rate, bool)
        or not isinstance(sample_rate, int)
        or sample_rate != EXPECTED_SAMPLE_RATE
    ):
        raise AudioChunkingError(
            "Manifest sample rate is invalid."
        )

    audio_duration = manifest_data.get("audio_duration")

    if (
        not _is_finite_number(audio_duration)
        or audio_duration <= 0
    ):
        raise AudioChunkingError(
            "Manifest audio duration must be a positive finite number."
        )

    chunks = manifest_data.get("chunks")

    if not isinstance(chunks, list) or not chunks:
        raise AudioChunkingError(
            "Manifest must contain at least one chunk."
        )

    total_chunks = manifest_data.get("total_chunks")

    if (
        isinstance(total_chunks, bool)
        or not isinstance(total_chunks, int)
        or total_chunks != len(chunks)
    ):
        raise AudioChunkingError(
            "Manifest total_chunks does not match its chunk entries."
        )

    previous_original_end = 0.0
    filenames = set()

    for position, item in enumerate(chunks):
        if not isinstance(item, dict):
            raise AudioChunkingError(
                f"Chunk entry {position} must be an object."
            )

        index = item.get("index")

        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or index != position
        ):
            raise AudioChunkingError(
                f"Invalid chunk index at position {position}."
            )

        filename = item.get("chunk")

        if (
            not isinstance(filename, str)
            or not filename
            or filename in {".", ".."}
            or Path(filename).name != filename
            or "/" in filename
            or "\\" in filename
            or Path(filename).suffix.lower() != ".wav"
        ):
            raise AudioChunkingError(
                f"Unsafe or invalid chunk filename at position {position}."
            )

        if filename in filenames:
            raise AudioChunkingError(
                f"Duplicate chunk filename: {filename}"
            )

        filenames.add(filename)

        for field in (
            "original_start",
            "original_end",
            "start",
            "end",
            "duration",
        ):
            if not _is_finite_number(item.get(field)):
                raise AudioChunkingError(
                    f"Invalid {field} value in chunk {position}."
                )

        if (
            isinstance(item.get("sample_rate"), bool)
            or not isinstance(item.get("sample_rate"), int)
            or item["sample_rate"] != EXPECTED_SAMPLE_RATE
        ):
            raise AudioChunkingError(
                f"Invalid sample rate in chunk {position}."
            )

        original_start = item["original_start"]
        original_end = item["original_end"]
        start = item["start"]
        end = item["end"]
        chunk_duration = item["duration"]

        if (
            original_start < 0
            or original_end <= original_start
            or original_end > audio_duration + MANIFEST_TIME_TOLERANCE
        ):
            raise AudioChunkingError(
                f"Invalid original boundaries in chunk {position}."
            )

        if (
            start < 0
            or end <= start
            or end > audio_duration + MANIFEST_TIME_TOLERANCE
        ):
            raise AudioChunkingError(
                f"Invalid padded boundaries in chunk {position}."
            )

        if (
            start > original_start + MANIFEST_TIME_TOLERANCE
            or end < original_end - MANIFEST_TIME_TOLERANCE
        ):
            raise AudioChunkingError(
                f"Chunk {position} does not cover its original boundaries."
            )

        calculated_duration = end - start

        if abs(calculated_duration - chunk_duration) > (
            2 / EXPECTED_SAMPLE_RATE
            + MANIFEST_TIME_TOLERANCE
        ):
            raise AudioChunkingError(
                f"Chunk {position} duration does not match its boundaries."
            )

        if position == 0:
            if abs(original_start) > MANIFEST_TIME_TOLERANCE:
                raise AudioChunkingError(
                    "The first chunk must start at the beginning of the audio."
                )

        elif abs(
            original_start - previous_original_end
        ) > MANIFEST_TIME_TOLERANCE:
            raise AudioChunkingError(
                f"Original timeline has a gap or overlap before chunk {position}."
            )

        previous_original_end = original_end

    if abs(
        previous_original_end - audio_duration
    ) > MANIFEST_TIME_TOLERANCE:
        raise AudioChunkingError(
            "The final chunk does not cover the original audio end."
        )

    return manifest_data


def _validate_staged_chunks(
    staging_directory: Path,
    expected_project_id: int,
) -> dict[str, Any]:
    """Validate the written manifest and every staged WAV chunk."""

    manifest_path = staging_directory / "manifest.json"

    manifest_data = _validate_chunk_manifest(
        manifest_path,
        expected_project_id,
    )

    for item in manifest_data["chunks"]:
        chunk_path = staging_directory / item["chunk"]

        if not chunk_path.is_file():
            raise AudioChunkingError(
                f"Staged chunk missing: {item['chunk']}"
            )

        try:
            info = sf.info(str(chunk_path))

        except Exception as exc:
            raise AudioChunkingError(
                f"Staged chunk is unreadable: {item['chunk']}: {exc}"
            ) from exc

        if info.channels != 1:
            raise AudioChunkingError(
                f"Staged chunk must be mono: {item['chunk']}"
            )

        if info.samplerate != EXPECTED_SAMPLE_RATE:
            raise AudioChunkingError(
                f"Staged chunk has an invalid sample rate: {item['chunk']}"
            )

        actual_duration = info.frames / info.samplerate

        if abs(
            actual_duration - item["duration"]
        ) > WAV_DURATION_TOLERANCE:
            raise AudioChunkingError(
                f"Staged WAV duration does not match manifest: {item['chunk']}"
            )

    return manifest_data


def _publish_chunks_directory(
    staging_directory: Path,
    chunks_directory: Path,
    backup_directory: Path,
) -> None:
    """
    Publish completed chunks while preserving the previous directory.

    Both staging and destination directories are created under
    the same parent so directory renames remain on the same volume.
    """

    old_directory_moved = False

    if chunks_directory.exists():
        os.replace(
            str(chunks_directory),
            str(backup_directory),
        )
        old_directory_moved = True

    try:
        os.replace(
            str(staging_directory),
            str(chunks_directory),
        )

    except Exception:
        if old_directory_moved and backup_directory.exists():
            try:
                os.replace(
                    str(backup_directory),
                    str(chunks_directory),
                )
                old_directory_moved = False

            except Exception as restore_error:
                raise AudioChunkingError(
                    "Publishing failed and the previous chunks directory "
                    f"could not be restored. Backup remains at: {backup_directory}. "
                    f"Restore error: {restore_error}"
                ) from restore_error

        raise

    # Publication succeeded. Backup cleanup must not invalidate it.
    if old_directory_moved:
        try:
            _remove_path(backup_directory)
        except OSError:
            pass


def prepare_project_audio_chunks(
    project_id: int,
    audio_path: str | Path,
) -> dict[str, Any]:
    """
    Split normalized project audio into overlapping WAV chunks.

    Input requirements:
        Mono audio
        16000 Hz sample rate

    Output:
        Project-specific chunks and manifest.json

    Safety:
        New chunks are prepared and validated separately.
        Existing chunks remain untouched until publication.
    """

    source = Path(audio_path).expanduser()

    if not source.is_file():
        raise FileNotFoundError(
            f"Audio file not found: {source}"
        )

    chunks_directory = get_chunks_directory(project_id)
    parent_directory = chunks_directory.parent

    parent_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    staging_directory = Path(
        tempfile.mkdtemp(
            prefix=f".chunks_staging_{project_id}_",
            dir=str(parent_directory),
        )
    )

    backup_directory = parent_directory / (
        f".chunks_backup_{project_id}_{uuid.uuid4().hex}"
    )

    try:
        try:
            audio, sample_rate = sf.read(
                str(source),
                dtype="float32",
            )

        except Exception as exc:
            raise AudioChunkingError(
                f"Could not read input audio: {exc}"
            ) from exc

        if audio.ndim != 1:
            raise AudioChunkingError(
                "Input audio must be mono."
            )

        if sample_rate != EXPECTED_SAMPLE_RATE:
            raise AudioChunkingError(
                f"Expected {EXPECTED_SAMPLE_RATE} Hz audio, "
                f"received {sample_rate} Hz."
            )

        if len(audio) == 0:
            raise AudioChunkingError(
                "Input audio contains no samples."
            )

        if not np.all(np.isfinite(audio)):
            raise AudioChunkingError(
                "Input audio contains invalid sample values."
            )

        duration = len(audio) / sample_rate

        silences = find_silences(
            audio,
            sample_rate,
        )

        boundaries = create_boundaries(
            duration,
            silences,
        )

        manifest = []

        for index in range(len(boundaries) - 1):
            original_start = boundaries[index]
            original_end = boundaries[index + 1]

            actual_start = max(
                0.0,
                original_start - PADDING_SECONDS,
            )

            actual_end = min(
                duration,
                original_end + PADDING_SECONDS,
            )

            start_sample = round(
                actual_start * sample_rate
            )

            end_sample = round(
                actual_end * sample_rate
            )

            chunk = audio[start_sample:end_sample]

            if len(chunk) == 0:
                raise AudioChunkingError(
                    f"Chunk {index + 1} is empty."
                )

            filename = f"chunk_{index + 1:02d}.wav"

            output_path = staging_directory / filename

            sf.write(
                str(output_path),
                chunk,
                sample_rate,
                subtype="PCM_16",
            )

            chunk_duration = len(chunk) / sample_rate

            manifest.append({
                "index": index,
                "chunk": filename,
                "original_start": round(original_start, 6),
                "original_end": round(original_end, 6),
                "start": round(actual_start, 6),
                "end": round(actual_end, 6),
                "duration": round(chunk_duration, 6),
                "sample_rate": sample_rate,
            })

        manifest_data = {
            "project_id": project_id,
            "source_audio": str(source.resolve()),
            "sample_rate": sample_rate,
            "audio_duration": round(duration, 6),
            "total_chunks": len(manifest),
            "target_chunk_seconds": TARGET_SECONDS,
            "padding_seconds": PADDING_SECONDS,
            "chunks": manifest,
        }

        manifest_path = staging_directory / "manifest.json"

        manifest_path.write_text(
            json.dumps(manifest_data, indent=4),
            encoding="utf-8",
        )

        # Validate all staged output before publishing anything.
        validated_manifest = _validate_staged_chunks(
            staging_directory,
            project_id,
        )

        _publish_chunks_directory(
            staging_directory,
            chunks_directory,
            backup_directory,
        )

    except Exception:
        if staging_directory.exists():
            try:
                _remove_path(staging_directory)
            except OSError:
                pass

        raise

    return {
        "project_id": project_id,
        "audio_duration": duration,
        "sample_rate": sample_rate,
        "total_chunks": len(validated_manifest["chunks"]),
        "chunks_directory": chunks_directory,
        "manifest_path": chunks_directory / "manifest.json",
        "chunks": validated_manifest["chunks"],
    }
