
import json
import math
import time
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
import sherpa_onnx
import soundfile as sf
from sqlmodel import Session

from app.services.asr_config_service import (
    get_asr_config,
    validate_asr_model,
)
from app.services.storage_service import get_chunks_directory


TIMESTAMP_TOLERANCE = 0.15
GAP_TOLERANCE = 0.02


class ASRInferenceError(Exception):
    """Raised when ASR inference or validation fails."""


def is_punctuation(text: str) -> bool:
    """Return True when all characters are punctuation."""

    return bool(text) and all(
        unicodedata.category(char).startswith("P")
        for char in text
    )


def group_tokens_into_words(
    tokens: list,
    timestamps: list,
    durations: list,
) -> list[dict[str, Any]]:
    """Convert Parakeet tokens into timestamped words."""

    if not (
        len(tokens) == len(timestamps) == len(durations)
    ):
        raise ASRInferenceError(
            "Token and timestamp counts do not match."
        )

    words = []

    current_word = ""
    current_start = None
    current_end = None

    def save_word():
        nonlocal current_word, current_start, current_end

        if current_word:
            words.append({
                "word": current_word,
                "start": float(current_start),
                "end": float(current_end),
            })

        current_word = ""
        current_start = None
        current_end = None

    for token, timestamp, duration in zip(
        tokens,
        timestamps,
        durations,
    ):
        token_text = token.strip()

        try:
            token_start = float(timestamp)
            token_duration = float(duration)
        except (TypeError, ValueError):
            raise ASRInferenceError(
                "Invalid token timestamp or duration."
            )

        if (
            not math.isfinite(token_start)
            or not math.isfinite(token_duration)
            or token_start < 0
            or token_duration < 0
        ):
            raise ASRInferenceError(
                "Token timestamps must be finite and non-negative."
            )

        token_end = token_start + token_duration

        if token[:1].isspace():
            save_word()

            if token_text:
                current_word = token_text
                current_start = token_start
                current_end = token_end

        elif not token_text:
            continue

        elif is_punctuation(token_text):
            if current_word:
                current_word += token_text
                current_end = max(current_end, token_end)

        elif not current_word:
            current_word = token_text
            current_start = token_start
            current_end = token_end

        else:
            current_word += token_text
            current_end = max(current_end, token_end)

    save_word()

    return words


def load_chunk_manifest(
    manifest_path: Path,
) -> dict[str, Any]:
    """Load and validate the production chunk manifest."""

    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Chunk manifest not found: {manifest_path}"
        )

    try:
        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise ASRInferenceError(
            f"Could not read chunk manifest: {exc}"
        ) from exc

    if not isinstance(manifest, dict):
        raise ASRInferenceError(
            "Invalid manifest structure."
        )

    chunks = manifest.get("chunks")
    duration = manifest.get("audio_duration")

    if not isinstance(chunks, list) or not chunks:
        raise ASRInferenceError(
            "Manifest contains no chunks."
        )

    try:
        audio_duration = float(duration)
    except (TypeError, ValueError):
        raise ASRInferenceError(
            "Invalid original audio duration."
        )

    if (
        not math.isfinite(audio_duration)
        or audio_duration <= 0
    ):
        raise ASRInferenceError(
            "Original audio duration must be positive."
        )

    if (
        isinstance(manifest.get("sample_rate"), bool)
        or manifest.get("sample_rate") != 16000
    ):
        raise ASRInferenceError(
            "Manifest must use a 16000 Hz sample rate."
        )

    previous_end = 0.0

    for index, item in enumerate(chunks):

        if not isinstance(item, dict):
            raise ASRInferenceError(
                f"Invalid chunk entry at position {index}."
            )

        filename = item.get("chunk")

        if (
            not isinstance(filename, str)
            or not filename
            or Path(filename).name != filename
        ):
            raise ASRInferenceError(
                f"Invalid chunk filename at position {index}."
            )

        try:
            start = float(item["start"])
            end = float(item["end"])
            chunk_duration = float(item["duration"])
        except (KeyError, TypeError, ValueError):
            raise ASRInferenceError(
                f"Invalid boundaries or duration for {filename}."
            ) from None

        if (
            not math.isfinite(start)
            or not math.isfinite(end)
            or start < 0
            or end <= start
            or end > audio_duration + GAP_TOLERANCE
        ):
            raise ASRInferenceError(
                f"Invalid boundaries for {filename}."
            )

        if (
            not math.isfinite(chunk_duration)
            or chunk_duration <= 0
        ):
            raise ASRInferenceError(
                f"Invalid duration for {filename}."
            )

        if abs((end - start) - chunk_duration) > GAP_TOLERANCE:
            raise ASRInferenceError(
                f"Chunk duration does not match boundaries for {filename}."
            )

        if index == 0 and abs(start) > GAP_TOLERANCE:
            raise ASRInferenceError(
                "The first chunk must start at the beginning."
            )

        if index > 0 and start > previous_end + GAP_TOLERANCE:
            raise ASRInferenceError(
                f"Audio gap detected before {filename}."
            )

        previous_end = end

    if abs(previous_end - audio_duration) > GAP_TOLERANCE:
        raise ASRInferenceError(
            "Final chunk does not cover the original audio ending."
        )

    return manifest


def create_recognizer(config: dict[str, Any]):
    """Load the configured Parakeet recognizer."""

    model_path = validate_asr_model(config)

    return sherpa_onnx.OfflineRecognizer.from_transducer(
        tokens=str(model_path / "tokens.txt"),
        encoder=str(model_path / "encoder.int8.onnx"),
        decoder=str(model_path / "decoder.int8.onnx"),
        joiner=str(model_path / "joiner.int8.onnx"),
        num_threads=config["asr_num_threads"],
        sample_rate=config["asr_sample_rate"],
        feature_dim=config["asr_feature_dim"],
        decoding_method=config["asr_decoding_method"],
        model_type=config["asr_model_type"],
    )


def transcribe_project_audio_chunks(
    session: Session,
    project_id: int,
    progress_callback=None,
) -> dict[str, Any]:
    """
    Transcribe all prepared project audio chunks.

    This function does not write to the database.

    Returns:
        Original-timeline timestamped words,
        full transcript and performance information.
    """

    total_pipeline_start = time.perf_counter()

    if (
        isinstance(project_id, bool)
        or not isinstance(project_id, int)
        or project_id < 1
    ):
        raise ValueError(
            "project_id must be a positive integer."
        )

    config = get_asr_config(session)

    model_path = validate_asr_model(config)

    chunks_directory = get_chunks_directory(project_id)

    manifest_path = chunks_directory / "manifest.json"

    manifest = load_chunk_manifest(manifest_path)

    chunk_items = manifest["chunks"]

    audio_duration = float(
        manifest["audio_duration"]
    )

    sample_rate = config["asr_sample_rate"]

    # Validate all chunk files before loading the model.
    for item in chunk_items:

        chunk_path = chunks_directory / item["chunk"]

        if not chunk_path.is_file():
            raise FileNotFoundError(
                f"Audio chunk not found: {chunk_path}"
            )

        try:
            info = sf.info(str(chunk_path))
        except Exception as exc:
            raise ASRInferenceError(
                f"Could not inspect {chunk_path.name}: {exc}"
            ) from exc

        if info.samplerate != sample_rate:
            raise ASRInferenceError(
                f"{chunk_path.name} has an invalid sample rate."
            )

        if info.channels != 1:
            raise ASRInferenceError(
                f"{chunk_path.name} must be mono."
            )

        expected_duration = float(item["duration"])

        if abs(info.duration - expected_duration) > 0.02:
            raise ASRInferenceError(
                f"{chunk_path.name} duration does not match manifest."
            )

    print("Loading Parakeet model...")

    model_start = time.perf_counter()

    recognizer = create_recognizer(config)

    model_load_seconds = (
        time.perf_counter() - model_start
    )

    print(
        f"Model loaded in {model_load_seconds:.2f} seconds."
    )

    final_words = []
    chunk_reports = []

    total_tokens = 0
    total_inference_seconds = 0.0
    total_chunk_audio_seconds = 0.0

    total_audio_read_seconds = 0.0
    total_stream_setup_seconds = 0.0
    total_waveform_accept_seconds = 0.0
    total_postprocess_seconds = 0.0

    for index, item in enumerate(chunk_items):

        chunk_number = index + 1

        chunk_path = chunks_directory / item["chunk"]

        print(
            f"[{chunk_number}/{len(chunk_items)}] "
            f"Transcribing {chunk_path.name}..."
        )

        audio_read_start = time.perf_counter()

        try:
            audio, actual_sample_rate = sf.read(
                str(chunk_path),
                dtype="float32",
            )
        except Exception as exc:
            raise ASRInferenceError(
                f"Could not read {chunk_path.name}: {exc}"
            ) from exc

        total_audio_read_seconds += (
            time.perf_counter() - audio_read_start
        )

        if audio.ndim != 1:
            raise ASRInferenceError(
                f"{chunk_path.name} must contain mono audio."
            )

        if actual_sample_rate != sample_rate:
            raise ASRInferenceError(
                f"Unexpected sample rate in {chunk_path.name}."
            )

        if len(audio) == 0 or not np.all(np.isfinite(audio)):
            raise ASRInferenceError(
                f"{chunk_path.name} contains invalid audio."
            )

        chunk_duration = len(audio) / sample_rate

        stream_setup_start = time.perf_counter()
        stream = recognizer.create_stream()
        total_stream_setup_seconds += (
            time.perf_counter() - stream_setup_start
        )

        waveform_accept_start = time.perf_counter()
        stream.accept_waveform(
            sample_rate,
            audio,
        )
        total_waveform_accept_seconds += (
            time.perf_counter() - waveform_accept_start
        )

        inference_start = time.perf_counter()

        recognizer.decode_stream(stream)

        inference_seconds = (
            time.perf_counter() - inference_start
        )

        postprocess_start = time.perf_counter()

        result = stream.result

        local_words = group_tokens_into_words(
            result.tokens,
            result.timestamps,
            result.durations,
        )

        chunk_start = float(item["start"])
        chunk_end = float(item["end"])

        global_words = []

        for word in local_words:

            local_start = word["start"]
            local_end = word["end"]

            if (
                local_end > chunk_duration + TIMESTAMP_TOLERANCE
                or local_start > chunk_duration + TIMESTAMP_TOLERANCE
            ):
                raise ASRInferenceError(
                    f"Invalid word timestamp in {chunk_path.name}."
                )

            global_start = chunk_start + local_start
            global_end = chunk_start + local_end

            if (
                global_start < 0
                or global_end > audio_duration + TIMESTAMP_TOLERANCE
            ):
                raise ASRInferenceError(
                    "Word timestamp falls outside original audio."
                )

            global_words.append({
                "word": word["word"],
                "start": round(global_start, 3),
                "end": round(global_end, 3),
                "chunk_index": chunk_number,
            })

        # Calculate ownership boundaries to remove
        # duplicate words caused by overlapping chunks.

        ownership_start = (
            0.0
            if index == 0
            else (
                float(chunk_items[index - 1]["end"])
                + chunk_start
            ) / 2
        )

        ownership_end = (
            audio_duration
            if index == len(chunk_items) - 1
            else (
                chunk_end
                + float(chunk_items[index + 1]["start"])
            ) / 2
        )

        retained_words = []

        for word in global_words:

            midpoint = (
                word["start"] + word["end"]
            ) / 2

            if (
                midpoint >= ownership_start
                and midpoint < ownership_end
            ):
                retained_words.append(word)

        final_words.extend(retained_words)

        total_postprocess_seconds += (
            time.perf_counter() - postprocess_start
        )

        token_count = len(result.tokens)

        total_tokens += token_count
        total_inference_seconds += inference_seconds
        total_chunk_audio_seconds += chunk_duration

        chunk_reports.append({
            "chunk": chunk_path.name,
            "chunk_index": chunk_number,
            "audio_start": chunk_start,
            "audio_end": chunk_end,
            "audio_duration": round(chunk_duration, 3),
            "inference_seconds": round(inference_seconds, 3),
            "tokens": token_count,
            "recognized_words": len(global_words),
            "retained_words": len(retained_words),
        })

        print(
            f"   Tokens: {token_count} | "
            f"Recognized: {len(global_words)} | "
            f"Kept: {len(retained_words)} | "
            f"Time: {inference_seconds:.2f}s"
        )

        if progress_callback is not None:
            progress_callback(
                completed_chunks=chunk_number,
                total_chunks=len(chunk_items),
            )

    finalization_start = time.perf_counter()

    final_words.sort(
        key=lambda word: (
            word["start"],
            word["end"],
        )
    )

    database_words = []

    for index, word in enumerate(final_words):

        if word["end"] < word["start"]:
            raise ASRInferenceError(
                "A word ends before its start time."
            )

        database_words.append({
            "word_index": index,
            "word": word["word"],
            "start_time": word["start"],
            "end_time": word["end"],
            "is_uncertain": False,
            "uncertainty_reason": None,
            "chunk_index": word["chunk_index"],
        })

    full_text = " ".join(
        word["word"] for word in database_words
    )

    total_postprocess_seconds += (
        time.perf_counter() - finalization_start
    )

    total_pipeline_seconds = (
        time.perf_counter() - total_pipeline_start
    )

    real_time_factor = (
        total_inference_seconds / audio_duration
    )

    report = {
        "project_id": project_id,
        "audio_duration": audio_duration,
        "language": config["asr_language"],
        "engine": config["asr_engine"],
        "model_name": config["asr_model_name"],
        "model_version": config["asr_model_version"],
        "model_load_seconds": round(model_load_seconds, 3),
        "total_pipeline_seconds": round(
            total_pipeline_seconds, 3
        ),
        "audio_read_seconds": round(
            total_audio_read_seconds, 3
        ),
        "stream_setup_seconds": round(
            total_stream_setup_seconds, 3
        ),
        "waveform_accept_seconds": round(
            total_waveform_accept_seconds, 3
        ),
        "postprocess_seconds": round(
            total_postprocess_seconds, 3
        ),
        "total_chunk_audio_seconds": round(
            total_chunk_audio_seconds, 3
        ),
        "total_inference_seconds": round(
            total_inference_seconds, 3
        ),
        "real_time_factor": round(
            real_time_factor, 3
        ),
        "total_chunks": len(chunk_items),
        "total_tokens": total_tokens,
        "final_word_count": len(database_words),
        "chunks": chunk_reports,
        "words": database_words,
        "full_text": full_text,
    }

    print("\nTRANSCRIPTION COMPLETE")
    print("Audio duration:", round(audio_duration, 2), "seconds")
    print("Total chunks:", len(chunk_items))
    print("Total words:", len(database_words))
    print("Inference time:", round(total_inference_seconds, 2), "seconds")
    print("Audio read time:", round(total_audio_read_seconds, 2), "seconds")
    print("Stream setup time:", round(total_stream_setup_seconds, 2), "seconds")
    print("Waveform acceptance time:", round(total_waveform_accept_seconds, 2), "seconds")
    print("Post-processing time:", round(total_postprocess_seconds, 2), "seconds")
    print("Total ASR pipeline time:", round(total_pipeline_seconds, 2), "seconds")
    print("Real-time factor:", round(real_time_factor, 3))

    return report
