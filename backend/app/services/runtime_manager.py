
import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
RUNTIME_DIRECTORY = PROJECT_ROOT / "Runtime"


def _runtime_candidates(name: str) -> list[Path]:
    candidates = [
        RUNTIME_DIRECTORY / name / f"{name}.exe",
        RUNTIME_DIRECTORY / f"{name}.exe",
        RUNTIME_DIRECTORY / name / "bin" / f"{name}.exe",
    ]

    if name == "ffmpeg":
        candidates.append(
            RUNTIME_DIRECTORY / "ffmpeg" / "bin" / "ffmpeg.exe"
        )
    elif name == "ffprobe":
        candidates.append(
            RUNTIME_DIRECTORY / "ffmpeg" / "bin" / "ffprobe.exe"
        )
    elif name == "node":
        candidates.append(
            RUNTIME_DIRECTORY / "node" / "node.exe"
        )

    return candidates


def resolve_executable(name: str) -> str | None:
    if name == "python":
        return str(Path(sys.executable).resolve())

    for candidate in _runtime_candidates(name):
        if candidate.is_file():
            return str(candidate.resolve())

    system_path = shutil.which(name)

    if system_path:
        return system_path

    if os.name == "nt":
        system_path = shutil.which(f"{name}.exe")
        if system_path:
            return system_path

    return None


def get_runtime_paths() -> dict:
    return {
        name: resolve_executable(name)
        for name in ("python", "ffmpeg", "ffprobe", "node")
    }


def check_runtime(name: str) -> dict:
    executable = resolve_executable(name)

    if not executable:
        return {
            "name": name,
            "available": False,
            "path": None,
            "version": None,
            "error": "Executable not found.",
        }

    version_argument = (
        "-version" if name in ("ffmpeg", "ffprobe") else "--version"
    )

    try:
        result = subprocess.run(
            [executable, version_argument],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            creationflags=(
                subprocess.CREATE_NO_WINDOW
                if os.name == "nt"
                else 0
            ),
        )

        output = (result.stdout or result.stderr).strip()
        first_line = output.splitlines()[0] if output else None

        return {
            "name": name,
            "available": result.returncode == 0,
            "path": executable,
            "version": first_line,
            "error": None if result.returncode == 0 else output,
        }

    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "name": name,
            "available": False,
            "path": executable,
            "version": None,
            "error": str(exc),
        }


def check_all_runtimes() -> dict:
    return {
        name: check_runtime(name)
        for name in ("python", "ffmpeg", "ffprobe", "node")
    }
