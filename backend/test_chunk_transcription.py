
import json
import time
import unicodedata
from pathlib import Path

import sherpa_onnx
import soundfile as sf


MODEL_DIR = Path(
    r"D:\DaniClipStudio\DaniClip-Data\models"
    r"\sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
)

CHUNKS_DIR = Path("test_chunks")
MANIFEST_FILE = CHUNKS_DIR / "manifest.json"

NUM_THREADS = 2


def is_punctuation(text):
    return bool(text) and all(
        unicodedata.category(char).startswith("P")
        for char in text
    )


def group_tokens_into_words(tokens, timestamps, durations):
    if not (len(tokens) == len(timestamps) == len(durations)):
        raise ValueError("Token and timestamp counts do not match.")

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
        tokens, timestamps, durations
    ):
        token_text = token.strip()

        if not token_text:
            continue

        token_start = float(timestamp)
        token_end = token_start + float(duration)

        if token[:1].isspace():
            save_word()
            current_word = token_text
            current_start = token_start
            current_end = token_end

        elif is_punctuation(token_text):
            if current_word:
                current_word += token_text

        elif not current_word:
            current_word = token_text
            current_start = token_start
            current_end = token_end

        else:
            current_word += token_text
            current_end = max(current_end, token_end)

    save_word()
    return words


def load_manifest():
    if not MANIFEST_FILE.exists():
        raise FileNotFoundError(MANIFEST_FILE)

    manifest = json.loads(
        MANIFEST_FILE.read_text(encoding="utf-8")
    )

    if not manifest:
        raise ValueError("Manifest contains no chunks.")

    previous_end = 0.0

    for index, item in enumerate(manifest):
        start = float(item["start"])
        end = float(item["end"])

        if end <= start:
            raise ValueError("Invalid chunk duration.")

        # Intentional overlap is allowed.
        # Missing audio gaps are not allowed.
        if index > 0 and start > previous_end + 0.02:
            raise ValueError(
                f"Audio gap detected before {item['chunk']}: "
                f"{start - previous_end:.3f}s"
            )

        previous_end = end

    return manifest


def main():
    print("=" * 65)
    print("DANICLIP STUDIO - PARAKEET CHUNK TRANSCRIPTION TEST")
    print("=" * 65)

    manifest = load_manifest()

    print(f"Chunks found: {len(manifest)}")
    print("Loading model...")

    load_start = time.perf_counter()

    recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
        tokens=str(MODEL_DIR / "tokens.txt"),
        encoder=str(MODEL_DIR / "encoder.int8.onnx"),
        decoder=str(MODEL_DIR / "decoder.int8.onnx"),
        joiner=str(MODEL_DIR / "joiner.int8.onnx"),
        num_threads=NUM_THREADS,
        sample_rate=16000,
        feature_dim=80,
        decoding_method="greedy_search",
        model_type="nemo_transducer",
    )

    model_load_time = time.perf_counter() - load_start

    print(f"Model loading time: {model_load_time:.2f}s")

    all_chunk_results = []
    final_words = []

    total_audio_seconds = 0.0
    total_inference_seconds = 0.0
    total_tokens = 0

    print("\nStarting chunk transcription...\n")

    for index, item in enumerate(manifest):
        chunk_number = index + 1

        chunk_path = CHUNKS_DIR / item["chunk"]

        if not chunk_path.exists():
            raise FileNotFoundError(chunk_path)

        chunk_audio, sample_rate = sf.read(
            str(chunk_path),
            dtype="float32"
        )

        if chunk_audio.ndim != 1:
            raise ValueError(f"{chunk_path.name} must be mono.")

        if sample_rate != 16000:
            raise ValueError(
                f"{chunk_path.name}: expected 16000 Hz, "
                f"got {sample_rate} Hz."
            )

        chunk_duration = len(chunk_audio) / sample_rate

        print(
            f"[{chunk_number}/{len(manifest)}] "
            f"Transcribing {chunk_path.name} "
            f"({chunk_duration:.2f}s)..."
        )

        stream = recognizer.create_stream()
        stream.accept_waveform(sample_rate, chunk_audio)

        inference_start = time.perf_counter()
        recognizer.decode_stream(stream)
        inference_time = time.perf_counter() - inference_start

        result = stream.result

        local_words = group_tokens_into_words(
            result.tokens,
            result.timestamps,
            result.durations
        )

        chunk_start = float(item["start"])
        chunk_end = float(item["end"])

        global_words = []

        for word in local_words:
            global_words.append({
                "word": word["word"],
                "start": round(chunk_start + word["start"], 3),
                "end": round(chunk_start + word["end"], 3),
                "chunk": chunk_number,
            })

        # Define the ownership area of this chunk.
        # This prevents words from overlapping chunks
        # from being included twice.
        ownership_start = (
            0.0
            if index == 0
            else (
                float(manifest[index - 1]["end"]) + chunk_start
            ) / 2
        )

        ownership_end = (
            float(manifest[-1]["end"])
            if index == len(manifest) - 1
            else (
                chunk_end + float(manifest[index + 1]["start"])
            ) / 2
        )

        retained_words = []

        for word in global_words:
            midpoint = (word["start"] + word["end"]) / 2

            if (
                midpoint >= ownership_start
                and midpoint < ownership_end
            ):
                retained_words.append(word)

        all_chunk_results.append({
            "chunk": chunk_path.name,
            "audio_start": chunk_start,
            "audio_end": chunk_end,
            "audio_duration": round(chunk_duration, 3),
            "inference_seconds": round(inference_time, 3),
            "tokens": len(result.tokens),
            "recognized_words": len(global_words),
            "retained_words": len(retained_words),
            "transcript": " ".join(
                word["word"] for word in global_words
            ),
            "words": global_words,
        })

        final_words.extend(retained_words)

        total_audio_seconds += chunk_duration
        total_inference_seconds += inference_time
        total_tokens += len(result.tokens)

        print(
            f"   Tokens: {len(result.tokens)} | "
            f"Words: {len(global_words)} | "
            f"Kept: {len(retained_words)} | "
            f"Time: {inference_time:.2f}s"
        )

    final_words.sort(key=lambda word: word["start"])

    full_transcript = " ".join(
        word["word"] for word in final_words
    )

    total_audio_duration = float(manifest[-1]["end"])

    report = {
        "model": MODEL_DIR.name,
        "audio_duration": round(total_audio_duration, 3),
        "model_load_seconds": round(model_load_time, 3),
        "total_chunk_audio_seconds": round(total_audio_seconds, 3),
        "total_inference_seconds": round(total_inference_seconds, 3),
        "real_time_factor": round(
            total_inference_seconds / total_audio_duration, 3
        ),
        "total_chunks": len(manifest),
        "total_tokens": total_tokens,
        "final_word_count": len(final_words),
        "chunks": all_chunk_results,
        "final_words": final_words,
        "full_transcript": full_transcript,
    }

    json_path = CHUNKS_DIR / "transcription_results.json"

    json_path.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    transcript_path = CHUNKS_DIR / "transcript.txt"

    transcript_lines = []

    for word in final_words:
        transcript_lines.append(
            f"{word['start']:8.2f}s - "
            f"{word['end']:8.2f}s  {word['word']}"
        )

    transcript_path.write_text(
        "\n".join(transcript_lines)
        + "\n\nFULL TRANSCRIPT\n"
        + full_transcript,
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("TRANSCRIPTION PERFORMANCE")
    print("=" * 65)

    print(f"Original audio duration: {total_audio_duration:.2f}s")
    print(f"Model loading time:      {model_load_time:.2f}s")
    print(f"Total chunk audio:       {total_audio_seconds:.2f}s")
    print(f"Total inference time:    {total_inference_seconds:.2f}s")
    print(
        f"Real-time factor:        "
        f"{total_inference_seconds / total_audio_duration:.3f}"
    )
    print(f"Total chunks:            {len(manifest)}")
    print(f"Total tokens:            {total_tokens}")
    print(f"Final words:             {len(final_words)}")

    print("\n" + "=" * 65)
    print("FINAL TRANSCRIPT")
    print("=" * 65)

    print(full_transcript)

    print("\n" + "=" * 65)
    print("SAVED FILES")
    print("=" * 65)
    print(json_path.resolve())
    print(transcript_path.resolve())


if __name__ == "__main__":
    main()
