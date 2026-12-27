
import subprocess
from pathlib import Path
from typing import Any

import soundfile as sf

from app.services.storage_service import get_audio_directory
from app.services.runtime_manager import resolve_executable


class AudioExtractionError(Exception):
    """Raised when audio extraction or validation fails."""


def extract_project_audio(
    project_id: int,
    source_path: str | Path,
    timeout_seconds: int = 3600,
) -> dict[str, Any]:
    """
    Extract and normalize audio from a local video/audio file.

    Output:
        Mono, 16 kHz, PCM 16-bit WAV.

    The source file is never modified.
    """

    if timeout_seconds < 1:
        raise ValueError("Timeout must be at least 1 second.")

    source = Path(source_path).expanduser()

    if not source.is_file():
        raise FileNotFoundError(
            f"Source media file not found: {source}"
        )

    source = source.resolve()

    ffmpeg_path = resolve_executable("ffmpeg")

    if not ffmpeg_path:
        raise AudioExtractionError(
            "FFmpeg was not found. Please place FFmpeg "
            "inside the DaniClip Runtime folder or install "
            "it and make sure it is available in PATH."
        )

    audio_directory = get_audio_directory(project_id)
    audio_directory.mkdir(parents=True, exist_ok=True)

    output_path = (
        audio_directory / "extracted.wav"
    ).resolve()

    if source == output_path:
        raise AudioExtractionError(
            "Source and output paths cannot be the same."
        )

    command = [
        ffmpeg_path,
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        "-f",
        "wav",
        str(output_path),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )

    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            f"Audio extraction timed out after "
            f"{timeout_seconds} seconds."
        ) from exc

    except OSError as exc:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            f"Could not execute FFmpeg: {exc}"
        ) from exc

    if result.returncode != 0:
        output_path.unlink(missing_ok=True)

        error_details = (
            result.stderr.strip()[-2000:]
            if result.stderr
            else "No FFmpeg error details available."
        )

        raise AudioExtractionError(
            f"FFmpeg audio extraction failed: {error_details}"
        )

    if not output_path.is_file():
        raise AudioExtractionError(
            "FFmpeg completed but the output audio file "
            "was not created."
        )

    if output_path.stat().st_size == 0:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            "Extracted audio file is empty."
        )

    try:
        audio_info = sf.info(str(output_path))

    except Exception as exc:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            f"Extracted audio could not be validated: {exc}"
        ) from exc

    if audio_info.samplerate != 16000:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            f"Invalid sample rate: {audio_info.samplerate}. "
            "Expected 16000 Hz."
        )

    if audio_info.channels != 1:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            f"Invalid channel count: {audio_info.channels}. "
            "Expected mono audio."
        )

    if audio_info.frames <= 0 or audio_info.duration <= 0:
        output_path.unlink(missing_ok=True)

        raise AudioExtractionError(
            "Extracted audio contains no usable samples."
        )

    return {
        "audio_path": output_path,
        "sample_rate": audio_info.samplerate,
        "channels": audio_info.channels,
        "frames": audio_info.frames,
        "duration": audio_info.duration,
        "format": audio_info.format,
        "subtype": audio_info.subtype,
        "file_size_bytes": output_path.stat().st_size,
    }
