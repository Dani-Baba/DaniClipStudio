
import time
import sherpa_onnx
import soundfile as sf
from pathlib import Path

MODEL_DIR = Path(
    r"D:\DaniClipStudio\DaniClip-Data\models"
    r"\sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
)

AUDIO_FILE = Path("test_long.wav")


def main():
    print("Loading audio...")
    audio, sample_rate = sf.read(str(AUDIO_FILE), dtype="float32")

    if audio.ndim != 1:
        raise ValueError("Audio must be mono.")

    audio_duration = len(audio) / sample_rate

    print(f"Audio duration: {audio_duration:.2f} seconds")
    print("Loading model...")

    load_start = time.perf_counter()

    recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
        tokens=str(MODEL_DIR / "tokens.txt"),
        encoder=str(MODEL_DIR / "encoder.int8.onnx"),
        decoder=str(MODEL_DIR / "decoder.int8.onnx"),
        joiner=str(MODEL_DIR / "joiner.int8.onnx"),
        num_threads=2,
        sample_rate=16000,
        feature_dim=80,
        decoding_method="greedy_search",
        model_type="nemo_transducer",
    )

    load_time = time.perf_counter() - load_start

    print(f"Model loading time: {load_time:.2f}s")
    print("Running transcription...")

    start = time.perf_counter()

    stream = recognizer.create_stream()
    stream.accept_waveform(sample_rate, audio)
    recognizer.decode_stream(stream)

    inference_time = time.perf_counter() - start
    result = stream.result

    tokens = result.tokens
    timestamps = result.timestamps
    durations = result.durations

    if not (len(tokens) == len(timestamps) == len(durations)):
        raise ValueError("Token and timestamp counts do not match.")

    words = []
    current_word = ""
    current_start = None
    current_end = None
    punctuation = set(".,!?;:'\"-–—()[]{}")

    def save_word():
        nonlocal current_word, current_start, current_end

        if current_word:
            words.append({
                "word": current_word,
                "start": current_start,
                "end": current_end,
            })

        current_word = ""
        current_start = None
        current_end = None

    for token, timestamp, duration in zip(tokens, timestamps, durations):
        token_text = token.strip()
        token_end = timestamp + duration

        if token[:1].isspace():
            save_word()
            current_word = token_text
            current_start = timestamp
            current_end = token_end

        elif token_text and all(c in punctuation for c in token_text):
            if current_word:
                current_word += token_text

        elif not current_word:
            current_word = token_text
            current_start = timestamp
            current_end = token_end

        else:
            current_word += token_text
            current_end = max(current_end, token_end)

    save_word()

    print("\n" + "=" * 60)
    print("PERFORMANCE RESULTS")
    print("=" * 60)
    print(f"Audio duration:       {audio_duration:.2f}s")
    print(f"Model loading:        {load_time:.2f}s")
    print(f"Inference time:       {inference_time:.2f}s")
    print(f"Real-time factor:     {inference_time / audio_duration:.3f}")
    print(f"Tokens recognized:    {len(tokens)}")
    print(f"Words grouped:        {len(words)}")

    print("\n" + "=" * 60)
    print("WORD TIMESTAMPS")
    print("=" * 60)

    for i, word in enumerate(words, 1):
        print(
            f"{i:03d}. {word['start']:7.2f}s - "
            f"{word['end']:7.2f}s  {word['word']}"
        )

    print("\n" + "=" * 60)
    print("FULL TRANSCRIPT")
    print("=" * 60)

    print(" ".join(word["word"] for word in words))


if __name__ == "__main__":
    main()
