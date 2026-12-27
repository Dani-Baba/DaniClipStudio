
import logging
import subprocess
import uuid

from pathlib import Path

from app.services.storage_service import (
    get_project_directory,
    get_source_directory,
)
from app.services.runtime_manager import resolve_executable


logger = logging.getLogger(__name__)


def generate_project_thumbnail(
    project_id: int,
    source_path: str | Path,
) -> Path | None:
    """
    Generate and permanently save a small JPEG thumbnail
    from a project's original source video.

    Returns the saved thumbnail path on success.
    Returns None on failure without interrupting upload/download.
    """

    temporary_path = None

    try:
        if not isinstance(project_id, int) or isinstance(project_id, bool):
            raise ValueError("Invalid project ID.")

        if project_id < 1:
            raise ValueError("Project ID must be positive.")

        ffmpeg_path = resolve_executable("ffmpeg")

        if not ffmpeg_path:
            raise FileNotFoundError("FFmpeg executable was not found.")

        source_file = Path(source_path)

        if not source_file.is_absolute() or source_file.is_symlink():
            raise ValueError("Invalid source video path.")

        source_directory = get_source_directory(project_id).resolve(
            strict=True
        )

        resolved_source = source_file.resolve(strict=True)

        if resolved_source.parent != source_directory:
            raise ValueError(
                "Source video is outside the project's source directory."
            )

        if not resolved_source.is_file():
            raise FileNotFoundError("Source video does not exist.")

        project_directory = get_project_directory(project_id).resolve(
            strict=True
        )

        if project_directory.is_symlink() or not project_directory.is_dir():
            raise ValueError("Invalid project storage directory.")

        thumbnail_path = project_directory / "thumbnail.jpg"

        temporary_path = project_directory / (
            f".thumbnail_{uuid.uuid4().hex}.jpg"
        )

        base_command = [
            ffmpeg_path,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(resolved_source),
            "-frames:v",
            "1",
            "-vf",
            "scale=min(640\\,iw):-2",
            "-q:v",
            "4",
            "-an",
        ]

        # First try a frame around one second into the video.
        attempts = [
            ["-ss", "1"],
            ["-ss", "0"],
        ]

        for seek_arguments in attempts:
            if temporary_path.exists():
                temporary_path.unlink()

            command = (
                base_command[:1]
                + seek_arguments
                + base_command[1:]
                + [str(temporary_path)]
            )

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )

            if (
                result.returncode == 0
                and temporary_path.is_file()
                and temporary_path.stat().st_size > 1000
            ):
                temporary_path.replace(thumbnail_path)

                logger.info(
                    "[THUMBNAIL] Generated project %s thumbnail: %s",
                    project_id,
                    thumbnail_path,
                )

                return thumbnail_path

        raise RuntimeError("FFmpeg could not extract a valid thumbnail.")

    except Exception as error:
        logger.warning(
            "[THUMBNAIL] Project %s thumbnail generation failed: %s",
            project_id,
            error,
        )

        return None

    finally:
        if temporary_path is not None:
            try:
                if temporary_path.exists():
                    temporary_path.unlink()
            except OSError:
                logger.warning(
                    "[THUMBNAIL] Could not remove temporary thumbnail: %s",
                    temporary_path,
                )
