
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from app.services import audio_chunking_service as chunking


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        chunks_dir = root / "projects" / "999" / "chunks"
        chunks_dir.mkdir(parents=True)

        old_chunk = chunks_dir / "chunk_01.wav"
        old_manifest = chunks_dir / "manifest.json"

        old_chunk.write_bytes(b"OLD_VALID_CHUNK")

        old_manifest.write_text(
            json.dumps({
                "project_id": 999,
                "total_chunks": 1,
                "chunks": [{"chunk": "chunk_01.wav"}],
            }),
            encoding="utf-8",
        )

        invalid_audio = root / "invalid.wav"
        invalid_audio.write_bytes(b"INVALID_AUDIO")

        original_chunk_data = old_chunk.read_bytes()
        original_manifest_data = old_manifest.read_bytes()

        with patch.object(
            chunking,
            "get_chunks_directory",
            return_value=chunks_dir,
        ):
            try:
                chunking.prepare_project_audio_chunks(
                    999,
                    invalid_audio,
                )

            except chunking.AudioChunkingError:
                print("INVALID AUDIO REJECTION: PASSED")

            except Exception as exc:
                raise AssertionError(
                    f"Unexpected exception: {exc}"
                ) from exc

            else:
                raise AssertionError(
                    "Invalid audio was unexpectedly accepted."
                )

        assert old_chunk.exists()
        assert old_chunk.read_bytes() == original_chunk_data
        print("OLD CHUNK PRESERVATION: PASSED")

        assert old_manifest.exists()
        assert old_manifest.read_bytes() == original_manifest_data
        print("OLD MANIFEST PRESERVATION: PASSED")

        assert not list(
            chunks_dir.parent.glob(".chunks_staging_999_*")
        )
        print("TEMPORARY STAGING CLEANUP: PASSED")

        print()
        print("CHUNKING SAFETY TEST: PASSED")
        print("Previous valid chunks were preserved.")
        print("REAL PROJECT DATA: NOT MODIFIED")


if __name__ == "__main__":
    main()
