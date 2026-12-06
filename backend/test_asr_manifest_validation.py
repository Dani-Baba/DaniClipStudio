
import json
import tempfile
from pathlib import Path

from app.services.asr_inference_service import (
    ASRInferenceError,
    load_chunk_manifest,
)


def valid_manifest():
    return {
        "audio_duration": 20.0,
        "sample_rate": 16000,
        "chunks": [
            {
                "chunk": "chunk_01.wav",
                "start": 0.0,
                "end": 10.0,
                "duration": 10.0,
            },
            {
                "chunk": "chunk_02.wav",
                "start": 9.99,
                "end": 20.0,
                "duration": 10.01,
            },
        ],
    }


def write_manifest(directory, manifest):
    path = directory / "manifest.json"
    path.write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )
    return path


def expect_rejection(directory, label, manifest):
    path = write_manifest(directory, manifest)

    try:
        load_chunk_manifest(path)
    except ASRInferenceError:
        print(f"{label}: PASSED")
        return
    else:
        raise AssertionError(
            f"{label}: Invalid manifest was accepted."
        )


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        path = write_manifest(root, valid_manifest())
        result = load_chunk_manifest(path)

        assert len(result["chunks"]) == 2
        print("VALID MANIFEST: PASSED")

        overlap_manifest = valid_manifest()
        overlap_manifest["chunks"][1]["start"] = 9.5
        overlap_manifest["chunks"][1]["duration"] = 10.5

        path = write_manifest(root, overlap_manifest)
        load_chunk_manifest(path)
        print("CHUNK OVERLAP ACCEPTANCE: PASSED")

        invalid_json = root / "invalid.json"
        invalid_json.write_text(
            "{invalid json",
            encoding="utf-8",
        )

        try:
            load_chunk_manifest(invalid_json)
        except ASRInferenceError:
            print("INVALID JSON REJECTION: PASSED")
        else:
            raise AssertionError("Invalid JSON was accepted.")

        try:
            load_chunk_manifest(root / "missing.json")
        except FileNotFoundError:
            print("MISSING MANIFEST REJECTION: PASSED")
        else:
            raise AssertionError("Missing manifest was accepted.")

        path = root / "root.json"
        path.write_text(json.dumps([]), encoding="utf-8")

        try:
            load_chunk_manifest(path)
        except ASRInferenceError:
            print("INVALID ROOT STRUCTURE: PASSED")
        else:
            raise AssertionError("Invalid root structure was accepted.")

        data = valid_manifest()
        data["chunks"] = []
        expect_rejection(root, "EMPTY CHUNKS REJECTION", data)

        data = valid_manifest()
        data["audio_duration"] = float("nan")
        expect_rejection(root, "NON-FINITE DURATION REJECTION", data)

        data = valid_manifest()
        data["audio_duration"] = -1
        expect_rejection(root, "NEGATIVE DURATION REJECTION", data)

        data = valid_manifest()
        del data["audio_duration"]
        expect_rejection(root, "MISSING DURATION REJECTION", data)

        data = valid_manifest()
        data["sample_rate"] = 44100
        expect_rejection(root, "SAMPLE RATE REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["chunk"] = "../chunk.wav"
        expect_rejection(root, "UNSAFE FILENAME REJECTION", data)

        data = valid_manifest()
        data["chunks"][0] = "chunk_01.wav"
        expect_rejection(root, "INVALID CHUNK ENTRY REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["start"] = float("nan")
        expect_rejection(root, "NON-FINITE START REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["end"] = 0
        expect_rejection(root, "INVALID END REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["duration"] = float("nan")
        expect_rejection(root, "NON-FINITE CHUNK DURATION REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["duration"] = -1
        expect_rejection(root, "NEGATIVE CHUNK DURATION REJECTION", data)

        data = valid_manifest()
        del data["chunks"][0]["duration"]
        expect_rejection(root, "MISSING CHUNK DURATION REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["duration"] = 9.0
        expect_rejection(root, "MISMATCHED CHUNK DURATION REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["duration"] = "invalid"
        expect_rejection(root, "MALFORMED CHUNK DURATION REJECTION", data)

        data = valid_manifest()
        data["chunks"][1]["start"] = 10.05
        data["chunks"][1]["duration"] = 9.95
        expect_rejection(root, "AUDIO GAP REJECTION", data)

        data = valid_manifest()
        data["chunks"][0]["start"] = 0.05
        data["chunks"][0]["duration"] = 9.95
        expect_rejection(root, "FIRST CHUNK BOUNDARY REJECTION", data)

        data = valid_manifest()
        data["chunks"][-1]["end"] = 19.9
        data["chunks"][-1]["duration"] = 9.91
        expect_rejection(root, "INCOMPLETE FINAL CHUNK REJECTION", data)

        data = valid_manifest()
        data["chunks"][-1]["end"] = 20.1
        data["chunks"][-1]["duration"] = 10.11
        expect_rejection(root, "EXCESSIVE FINAL BOUNDARY REJECTION", data)

    print()
    print("ASR MANIFEST VALIDATION TEST: PASSED")
    print("REAL PROJECT DATA: NOT MODIFIED")


if __name__ == "__main__":
    main()
