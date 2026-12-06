
import copy
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

from app.services import audio_chunking_service as chunking


PROJECT_ID = 987656


def expect_rejection(label, callback):
    try:
        callback()

    except chunking.AudioChunkingError:
        print(f"{label}: PASSED")

    except Exception as exc:
        raise AssertionError(
            f"{label}: Unexpected exception: {exc}"
        ) from exc

    else:
        raise AssertionError(
            f"{label}: Invalid data was accepted."
        )


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        chunks_directory = (
            root / "projects" / str(PROJECT_ID) / "chunks"
        )

        audio_path = root / "test_audio.wav"

        sample_rate = 16000
        duration = 50

        samples = (
            0.1 * np.sin(
                2 * np.pi * 440
                * np.arange(sample_rate * duration)
                / sample_rate
            )
        ).astype(np.float32)

        sf.write(
            str(audio_path),
            samples,
            sample_rate,
            subtype="PCM_16",
        )

        with patch.object(
            chunking,
            "get_chunks_directory",
            return_value=chunks_directory,
        ):
            result = chunking.prepare_project_audio_chunks(
                PROJECT_ID,
                audio_path,
            )

        manifest_path = result["manifest_path"]
        assert manifest_path.is_file()

        original_manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        # Valid manifest must be accepted.
        validated = chunking._validate_staged_chunks(
            chunks_directory,
            PROJECT_ID,
        )

        assert validated["total_chunks"] == result["total_chunks"]
        print("VALID MANIFEST: PASSED")

        def reject_manifest(mutator):
            data = copy.deepcopy(original_manifest)
            mutator(data)

            manifest_path.write_text(
                json.dumps(data),
                encoding="utf-8",
            )

            expect_rejection(
                "INVALID MANIFEST REJECTION",
                lambda: chunking._validate_chunk_manifest(
                    manifest_path,
                    PROJECT_ID,
                ),
            )

        # Wrong project ID.
        reject_manifest(
            lambda data: data.update({"project_id": 123})
        )
        print("PROJECT ID VALIDATION: PASSED")

        # Incorrect chunk count.
        reject_manifest(
            lambda data: data.update({
                "total_chunks": data["total_chunks"] + 1
            })
        )
        print("CHUNK COUNT VALIDATION: PASSED")

        # Duplicate filename.
        def duplicate_filename(data):
            data["chunks"][1]["chunk"] = data["chunks"][0]["chunk"]

        reject_manifest(duplicate_filename)
        print("DUPLICATE FILENAME VALIDATION: PASSED")

        # Path traversal filename.
        def unsafe_filename(data):
            data["chunks"][0]["chunk"] = "../outside.wav"

        reject_manifest(unsafe_filename)
        print("UNSAFE FILENAME VALIDATION: PASSED")

        # Invalid timeline boundary.
        def invalid_boundary(data):
            data["chunks"][0]["original_end"] = -1

        reject_manifest(invalid_boundary)
        print("TIMELINE VALIDATION: PASSED")

        # Incorrect sample rate.
        def invalid_sample_rate(data):
            data["chunks"][0]["sample_rate"] = 44100

        reject_manifest(invalid_sample_rate)
        print("SAMPLE RATE VALIDATION: PASSED")

        # Invalid JSON.
        manifest_path.write_text(
            "{ invalid json",
            encoding="utf-8",
        )

        expect_rejection(
            "INVALID JSON REJECTION",
            lambda: chunking._validate_chunk_manifest(
                manifest_path,
                PROJECT_ID,
            ),
        )

        # Restore valid manifest.
        manifest_path.write_text(
            json.dumps(original_manifest, indent=4),
            encoding="utf-8",
        )

        # Missing chunk file.
        first_chunk = (
            chunks_directory / original_manifest["chunks"][0]["chunk"]
        )

        original_chunk_data = first_chunk.read_bytes()
        first_chunk.unlink()

        expect_rejection(
            "MISSING WAV REJECTION",
            lambda: chunking._validate_staged_chunks(
                chunks_directory,
                PROJECT_ID,
            ),
        )

        first_chunk.write_bytes(original_chunk_data)

        # Corrupt chunk file.
        first_chunk.write_bytes(b"INVALID WAV DATA")

        expect_rejection(
            "CORRUPT WAV REJECTION",
            lambda: chunking._validate_staged_chunks(
                chunks_directory,
                PROJECT_ID,
            ),
        )

        print()
        print("MANIFEST VALIDATION TEST: PASSED")
        print("TEST PROJECT ID:", PROJECT_ID)
        print("REAL PROJECT DATA: NOT MODIFIED")


if __name__ == "__main__":
    main()
