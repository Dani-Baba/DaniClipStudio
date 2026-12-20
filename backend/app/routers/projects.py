
from datetime import datetime, timezone
from pathlib import Path
from typing import List
import mimetypes
import os
import shutil
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlmodel import Session, select

from app.database import engine, get_session
from app.models.project import Project
from app.services.storage_service import (
    PROJECTS_DIRECTORY,
    get_project_directory,
    get_source_directory,
)


router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


@router.post("/", response_model=Project)
def create_project(
    project: Project,
    session: Session = Depends(get_session)
):
    project.id = None

    session.add(project)
    session.commit()
    session.refresh(project)

    return project


@router.get("/", response_model=List[Project])
def get_projects(
    session: Session = Depends(get_session)
):
    statement = select(Project).order_by(Project.id.desc())
    return session.exec(statement).all()


@router.get("/{project_id}/thumbnail")
def get_project_thumbnail(
    project_id: int,
    session: Session = Depends(get_session)
):
    """Serve the permanently saved thumbnail for this project."""

    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    if not project.thumbnail_path:
        raise HTTPException(
            status_code=404,
            detail="Project thumbnail is not available."
        )

    try:
        stored_path = Path(project.thumbnail_path)

        if not stored_path.is_absolute() or stored_path.is_symlink():
            raise HTTPException(
                status_code=404,
                detail="Project thumbnail is unavailable."
            )

        project_directory = get_project_directory(project_id)

        if project_directory.is_symlink():
            raise HTTPException(
                status_code=403,
                detail="Project storage folder failed safety validation."
            )

        storage_root = PROJECTS_DIRECTORY.resolve(strict=True)
        resolved_project = project_directory.resolve(strict=True)

        if (
            resolved_project.parent != storage_root
            or resolved_project.name != str(project_id)
            or not resolved_project.is_dir()
        ):
            raise HTTPException(
                status_code=403,
                detail="Project storage path failed safety validation."
            )

        resolved_thumbnail = stored_path.resolve(strict=True)
        expected_thumbnail = resolved_project / "thumbnail.jpg"

        if (
            resolved_thumbnail != expected_thumbnail
            or resolved_thumbnail.parent != resolved_project
            or resolved_thumbnail.name != "thumbnail.jpg"
            or not resolved_thumbnail.is_file()
        ):
            raise HTTPException(
                status_code=404,
                detail="Project thumbnail file was not found."
            )

    except HTTPException:
        raise

    except (OSError, RuntimeError, ValueError):
        raise HTTPException(
            status_code=404,
            detail="Project thumbnail is unavailable."
        )

    return FileResponse(
        path=resolved_thumbnail,
        media_type="image/jpeg",
        content_disposition_type="inline",
        headers={
            "Cache-Control": "public, max-age=86400"
        }
    )


@router.get("/{project_id}/source-video")
def get_project_source_video(
    project_id: int,
    session: Session = Depends(get_session)
):
    """Safely stream this project's original source video."""

    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    if not project.source_path:
        raise HTTPException(
            status_code=404,
            detail="This project does not have a source video."
        )

    try:
        stored_path = Path(project.source_path)

        if not stored_path.is_absolute() or stored_path.is_symlink():
            raise HTTPException(
                status_code=404,
                detail="The registered source video is unavailable."
            )

        expected_directory = get_source_directory(
            project_id
        ).resolve(strict=True)

        resolved_path = stored_path.resolve(strict=True)

        if resolved_path.parent != expected_directory:
            raise HTTPException(
                status_code=403,
                detail="The source video is outside this project's storage."
            )

        if not resolved_path.name.startswith("source_"):
            raise HTTPException(
                status_code=403,
                detail="Invalid source video filename."
            )

        if not resolved_path.is_file():
            raise HTTPException(
                status_code=404,
                detail="The source video file was not found."
            )

    except HTTPException:
        raise

    except (OSError, RuntimeError, ValueError):
        raise HTTPException(
            status_code=404,
            detail="The registered source video is unavailable."
        )

    media_type, _ = mimetypes.guess_type(str(resolved_path))

    return FileResponse(
        path=resolved_path,
        media_type=media_type or "application/octet-stream",
        content_disposition_type="inline"
    )


@router.get("/{project_id}", response_model=Project)
def get_project(
    project_id: int,
    session: Session = Depends(get_session)
):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project


@router.patch("/{project_id}", response_model=Project)
def update_project(
    project_id: int,
    updated_data: Project,
    session: Session = Depends(get_session)
):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    update_values = updated_data.model_dump(
        exclude_unset=True,
        exclude={"id", "created_at", "updated_at"}
    )

    for key, value in update_values.items():
        setattr(project, key, value)

    project.updated_at = datetime.now(timezone.utc)

    session.add(project)
    session.commit()
    session.refresh(project)

    return project


def _restore_project_folder(
    original_path: Path,
    quarantine_path: Path
):
    """Restore a quarantined folder if the database transaction fails."""

    if not quarantine_path.exists():
        return

    if original_path.exists():
        raise RuntimeError(
            "Cannot restore project folder because its original "
            "location is already occupied."
        )

    os.replace(quarantine_path, original_path)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_project(project_id: int):
    """
    Delete a project and all dependent database records and files.

    Protects active jobs and quarantines project storage before
    committing database deletion.
    """

    if project_id < 1:
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID."
        )

    project_directory = PROJECTS_DIRECTORY / str(project_id)
    quarantine_path = None
    folder_moved = False
    transaction_committed = False

    with engine.connect() as connection:
        try:
            # Prevent concurrent database writes during deletion.
            connection.exec_driver_sql("BEGIN IMMEDIATE")

            project = connection.execute(
                text(
                    "SELECT id FROM project WHERE id = :project_id"
                ),
                {"project_id": project_id}
            ).first()

            if not project:
                raise HTTPException(
                    status_code=404,
                    detail="Project not found."
                )

            # Never delete a project while its processing is active.
            active_job = connection.execute(
                text("""
                    SELECT id, status
                    FROM processingjob
                    WHERE project_id = :project_id
                    AND status IN (
                        'queued',
                        'processing',
                        'cancelling'
                    )
                    LIMIT 1
                """),
                {"project_id": project_id}
            ).first()

            if active_job:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "This project cannot be deleted while a "
                        f"processing job is {active_job.status}. "
                        "Wait until processing finishes."
                    )
                )

            # Validate the project folder before touching the filesystem.
            if project_directory.is_symlink():
                raise HTTPException(
                    status_code=403,
                    detail="Project storage folder cannot be a symbolic link."
                )

            if project_directory.exists():
                storage_root = PROJECTS_DIRECTORY.resolve(strict=True)
                resolved_project = project_directory.resolve(strict=True)

                if (
                    resolved_project.parent != storage_root
                    or resolved_project.name != str(project_id)
                    or not resolved_project.is_dir()
                ):
                    raise HTTPException(
                        status_code=403,
                        detail="Project storage path failed safety validation."
                    )

                quarantine_path = storage_root / (
                    f".delete_project_{project_id}_{uuid.uuid4().hex}"
                )

                # Same-volume rename keeps the folder recoverable
                # until the database transaction commits.
                os.replace(project_directory, quarantine_path)
                folder_moved = True

            # Remove dependent records in foreign-key-safe order.
            connection.execute(
                text("""
                    DELETE FROM captiontrack
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            connection.execute(
                text("""
                    DELETE FROM transcriptword
                    WHERE transcript_id IN (
                        SELECT id
                        FROM originaltranscript
                        WHERE project_id = :project_id
                    )
                """),
                {"project_id": project_id}
            )

            connection.execute(
                text("""
                    DELETE FROM generatedclip
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            connection.execute(
                text("""
                    DELETE FROM originaltranscript
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            connection.execute(
                text("""
                    DELETE FROM projectgenerationsettings
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            connection.execute(
                text("""
                    DELETE FROM processingjob
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            connection.execute(
                text("""
                    DELETE FROM project
                    WHERE id = :project_id
                """),
                {"project_id": project_id}
            )

            connection.commit()
            transaction_committed = True

        except HTTPException:
            connection.rollback()

            if folder_moved and quarantine_path is not None:
                try:
                    _restore_project_folder(
                        project_directory,
                        quarantine_path
                    )
                except OSError as restore_error:
                    raise HTTPException(
                        status_code=500,
                        detail=(
                            "Database deletion was cancelled, but project "
                            "folder restoration failed. Recovery folder: "
                            f"{quarantine_path}. Error: {restore_error}"
                        )
                    )

            raise

        except PermissionError as error:
            connection.rollback()

            if folder_moved and quarantine_path is not None:
                try:
                    _restore_project_folder(
                        project_directory,
                        quarantine_path
                    )
                except OSError as restore_error:
                    raise HTTPException(
                        status_code=500,
                        detail=(
                            "Project folder restoration failed. Recovery "
                            f"folder: {quarantine_path}. Error: {restore_error}"
                        )
                    )

            raise HTTPException(
                status_code=409,
                detail=(
                    "Windows could not move or access the project folder. "
                    "Close any video player or application using its files "
                    "and try again. "
                    f"Details: {error}"
                )
            )

        except Exception as error:
            connection.rollback()

            if folder_moved and quarantine_path is not None:
                try:
                    _restore_project_folder(
                        project_directory,
                        quarantine_path
                    )
                except OSError as restore_error:
                    raise HTTPException(
                        status_code=500,
                        detail=(
                            "Database deletion failed and project folder "
                            "restoration also failed. Recovery folder: "
                            f"{quarantine_path}. Error: {restore_error}"
                        )
                    )

            raise HTTPException(
                status_code=500,
                detail=f"Project deletion failed: {error}"
            )

    # Database is now permanently committed as deleted.
    # Only now is the quarantined folder permanently removed.
    if transaction_committed and folder_moved and quarantine_path is not None:
        try:
            shutil.rmtree(quarantine_path)
        except OSError as error:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Project database records were deleted, but some "
                    "project files could not be removed. Close any "
                    "application using those files and manually check: "
                    f"{quarantine_path}. Details: {error}"
                )
            )

    return None
