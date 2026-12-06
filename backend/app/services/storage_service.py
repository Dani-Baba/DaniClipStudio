
from pathlib import Path

from app.database import DATA_DIRECTORY


# Main project storage directory
PROJECTS_DIRECTORY = DATA_DIRECTORY / "projects"


def get_project_directory(project_id: int) -> Path:
    """Return the storage directory for a project."""

    if not isinstance(project_id, int) or isinstance(project_id, bool):
        raise ValueError("Project ID must be an integer.")

    if project_id < 1:
        raise ValueError("Project ID must be positive.")

    return PROJECTS_DIRECTORY / str(project_id)


def get_source_directory(project_id: int) -> Path:
    """Return the project's original source video directory."""

    return get_project_directory(project_id) / "source"


def get_audio_directory(project_id: int) -> Path:
    """Return the project's extracted audio directory."""

    return get_project_directory(project_id) / "audio"


def get_chunks_directory(project_id: int) -> Path:
    """Return the project's audio chunks directory."""

    return get_audio_directory(project_id) / "chunks"


def get_temporary_directory(project_id: int) -> Path:
    """Return the project's temporary processing directory."""

    return get_project_directory(project_id) / "temporary"


def get_generated_clips_directory(project_id: int) -> Path:
    """Return the project's generated clips directory."""

    return get_project_directory(project_id) / "clips"


def get_exports_directory(project_id: int) -> Path:
    """Return the project's export directory."""

    return get_project_directory(project_id) / "exports"


def ensure_project_storage(project_id: int) -> dict[str, Path]:
    """
    Create all standard project storage directories.

    Returns all directory paths.
    """

    directories = {
        "project": get_project_directory(project_id),
        "source": get_source_directory(project_id),
        "audio": get_audio_directory(project_id),
        "chunks": get_chunks_directory(project_id),
        "temporary": get_temporary_directory(project_id),
        "clips": get_generated_clips_directory(project_id),
        "exports": get_exports_directory(project_id),
    }

    for directory in directories.values():
        directory.mkdir(parents=True, exist_ok=True)

    return directories
