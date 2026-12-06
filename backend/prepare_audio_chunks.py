
import json
from pathlib import Path

import numpy as np
import soundfile as sf


INPUT_FILE = Path("test_conversation.wav")
OUTPUT_DIR = Path("test_chunks")

TARGET_SECONDS = 20.0
MIN_CHUNK_SECONDS = 15.0
MAX_CHUNK_SECONDS = 25.0

FRAME_SECONDS = 0.02
SILENCE_THRESHOLD_DB = -35.0
MIN_SILENCE_SECONDS = 0.30
PADDING_SECONDS = 0.10


def find_silences(audio, sample_rate):
    frame_size = int(FRAME_SECONDS * sample_rate)
    total_frames = len(audio) // frame_size

    trimmed = audio[:total_frames * frame_size]
    frames = trimmed.reshape(total_frames, frame_size)

    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    db = 20 * np.log10(np.maximum(rms, 1e-10))

    silent = db <= SILENCE_THRESHOLD_DB

    minimum_frames = int(MIN_SILENCE_SECONDS / FRAME_SECONDS)

    silences = []
    start = None

    for i, is_silent in enumerate(silent):
        if is_silent and start is None:
            start = i
        elif not is_silent and start is not None:
            if i - start >= minimum_frames:
                silences.append((
                    start * FRAME_SECONDS,
                    i * FRAME_SECONDS
                ))
            start = None

    if start is not None:
        if total_frames - start >= minimum_frames:
            silences.append((
                start * FRAME_SECONDS,
                total_frames * FRAME_SECONDS
            ))

    return silences


def create_boundaries(duration, silences):
    boundaries = [0.0]
    current = 0.0

    while duration - current > MAX_CHUNK_SECONDS:
        target = current + TARGET_SECONDS

        candidates = []

        for silence_start, silence_end in silences:
            midpoint = (silence_start + silence_end) / 2

            if (
                current + MIN_CHUNK_SECONDS <= midpoint
                <= min(current + MAX_CHUNK_SECONDS, duration)
            ):
                candidates.append(midpoint)

        if candidates:
            cut = min(candidates, key=lambda x: abs(x - target))
        else:
            cut = min(target, duration)

        if cut <= current:
            raise RuntimeError("Invalid chunk boundary detected.")

        boundaries.append(cut)
        current = cut

    boundaries.append(duration)
    return boundaries


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    OUTPUT_DIR.mkdir(exist_ok=True)

    print("Loading audio...")
    audio, sample_rate = sf.read(
        str(INPUT_FILE),
        dtype="float32"
    )

    if audio.ndim != 1:
        raise ValueError("Input audio must be mono.")

    duration = len(audio) / sample_rate

    print(f"Audio duration: {duration:.2f}s")
    print(f"Sample rate: {sample_rate} Hz")

    print("Detecting silence...")
    silences = find_silences(audio, sample_rate)

    print(f"Detected silence regions: {len(silences)}")

    boundaries = create_boundaries(duration, silences)

    manifest = []

    print("\nCreating chunks...")

    for index in range(len(boundaries) - 1):
        start = boundaries[index]
        end = boundaries[index + 1]

        # Add a small overlap around boundaries.
        actual_start = max(0.0, start - PADDING_SECONDS)
        actual_end = min(duration, end + PADDING_SECONDS)

        start_sample = round(actual_start * sample_rate)
        end_sample = round(actual_end * sample_rate)

        chunk = audio[start_sample:end_sample]

        filename = f"chunk_{index + 1:02d}.wav"
        output_path = OUTPUT_DIR / filename

        sf.write(
            str(output_path),
            chunk,
            sample_rate,
            subtype="PCM_16"
        )

        item = {
            "chunk": filename,
            "start": round(actual_start, 3),
            "end": round(actual_end, 3),
            "duration": round(len(chunk) / sample_rate, 3)
        }

        manifest.append(item)

        print(
            f"{filename}: "
            f"{item['start']:.2f}s - {item['end']:.2f}s "
            f"({item['duration']:.2f}s)"
        )

    manifest_path = OUTPUT_DIR / "manifest.json"

    manifest_path.write_text(
        json.dumps(manifest, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 50)
    print("CHUNK PREPARATION COMPLETE")
    print("=" * 50)
    print(f"Total chunks: {len(manifest)}")
    print(f"Output folder: {OUTPUT_DIR.resolve()}")
    print(f"Manifest: {manifest_path.resolve()}")


if __name__ == "__main__":
    main()
