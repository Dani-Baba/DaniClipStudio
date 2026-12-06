
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

from app.services import audio_chunking_service as chunking


PROJECT_ID = 987655


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        parent = root / "projects" / str(PROJECT_ID)
        chunks_dir = parent / "chunks"
        chunks_dir.mkdir(parents=True)

        # Simulate previously valid chunks.
        (chunks_dir / "chunk_01.wav").write_bytes(
            b"OLD_VALID_CHUNK"
        )

        (chunks_dir / "manifest.json").write_text(
            json.dumps({
                "project_id": PROJECT_ID,
                "total_chunks": 1,
                "chunks": [{"chunk": "chunk_01.wav"}],
            }),
            encoding="utf-8",
        )

        # Create valid replacement audio.
        audio_path = root / "replacement.wav"
        sample_rate = 16000
        duration = 50

        samples = (
            0.1 * np.sin(
                2 * np.pi * 440 *
                np.arange(sample_rate * duration)
                / sample_rate
            )
        ).astype(np.float32)

        sf.write(
            str(audio_path),
            samples,
            sample_rate,
            subtype="PCM_16",
        )

        def fail_backup_cleanup(path):
            if ".chunks_backup_" in path.name:
                raise PermissionError(
                    "Simulated backup cleanup failure"
                )

            if path.is_dir():
                import shutil
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()

        with (
            patch.object(
                chunking,
                "get_chunks_directory",
                return_value=chunks_dir,
            ),
            patch.object(
                chunking,
                "_remove_path",
                side_effect=fail_backup_cleanup,
            ),
        ):
            result = chunking.prepare_project_audio_chunks(
                PROJECT_ID,
                audio_path,
            )

        # New chunks must remain successfully published.
        assert chunks_dir.is_dir()
        print("NEW DIRECTORY PUBLISHED: PASSED")

        manifest_path = chunks_dir / "manifest.json"
        assert manifest_path.is_file()

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        assert manifest["project_id"] == PROJECT_ID
        assert manifest["total_chunks"] == result["total_chunks"]
        print("NEW MANIFEST VALIDATION: PASSED")

        for item in manifest["chunks"]:
            assert (chunks_dir / item["chunk"]).is_file()

        assert not (chunks_dir / "chunk_01.wav").read_bytes() == b"OLD_VALID_CHUNK"
        print("NEW CHUNK DATA VALIDATION: PASSED")

        backups = list(
            parent.glob(f".chunks_backup_{PROJECT_ID}_*")
        )

        assert backups, "Expected backup to remain after simulated cleanup failure."
        print("BACKUP PRESERVED AFTER CLEANUP FAILURE: PASSED")

        print()
        print("BACKUP CLEANUP FAILURE TEST: PASSED")
        print("NEW CHUNKS REMAIN AVAILABLE.")
        print("TEST PROJECT ID:", PROJECT_ID)


if __name__ == "__main__":
    main()
