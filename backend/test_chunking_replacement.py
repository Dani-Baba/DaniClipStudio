
import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from app.services.audio_chunking_service import (
    prepare_project_audio_chunks,
)
from app.services.storage_service import get_chunks_directory


PROJECT_ID = 987654


def main():
    chunks_directory = Path(
        get_chunks_directory(PROJECT_ID)
    )

    parent_directory = chunks_directory.parent

    test_audio = parent_directory / "replacement_test.wav"

    if chunks_directory.exists():
        raise RuntimeError(
            "Test chunks directory already exists. "
            "Refusing to overwrite existing data."
        )

    parent_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:
        # Create valid 50-second mono test audio.
        sample_rate = 16000
        duration = 50

        audio = (
            0.1 * np.sin(
                2 * np.pi * 440 *
                np.arange(sample_rate * duration) /
                sample_rate
            )
        ).astype(np.float32)

        sf.write(
            str(test_audio),
            audio,
            sample_rate,
            subtype="PCM_16",
        )

        # First successful generation.
        first_result = prepare_project_audio_chunks(
            PROJECT_ID,
            test_audio,
        )

        first_manifest_path = (
            chunks_directory / "manifest.json"
        )

        assert first_manifest_path.is_file()
        assert first_result["total_chunks"] >= 1

        old_chunk_names = {
            item["chunk"]
            for item in first_result["chunks"]
        }

        # Second successful generation.
        second_result = prepare_project_audio_chunks(
            PROJECT_ID,
            test_audio,
        )

        assert second_result["total_chunks"] >= 1

        new_manifest = json.loads(
            first_manifest_path.read_text(
                encoding="utf-8"
            )
        )

        assert (
            new_manifest["project_id"]
            == PROJECT_ID
        )

        assert (
            new_manifest["total_chunks"]
            == second_result["total_chunks"]
        )

        for item in new_manifest["chunks"]:
            assert (
                chunks_directory / item["chunk"]
            ).is_file()

        print("FIRST GENERATION: PASSED")
        print("SECOND GENERATION: PASSED")
        print("NEW MANIFEST VALIDATION: PASSED")
        print("NEW CHUNK FILE VALIDATION: PASSED")

        staging_folders = list(
            parent_directory.glob(
                f".chunks_staging_{PROJECT_ID}_*"
            )
        )

        assert not staging_folders

        print("STAGING CLEANUP: PASSED")
        print()
        print("CHUNK REPLACEMENT TEST: PASSED")
        print("TEST PROJECT ID:", PROJECT_ID)

    finally:
        if chunks_directory.exists():
            import shutil
            shutil.rmtree(chunks_directory)

        if test_audio.exists():
            test_audio.unlink()


if __name__ == "__main__":
    main()
