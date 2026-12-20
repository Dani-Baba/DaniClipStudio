
from pathlib import Path
from typing import List, Optional
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlmodel import Session, SQLModel, Field, select

from app.database import engine, get_session
from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.models.generated_clip import GeneratedClip
from app.services.storage_service import get_generated_clips_directory


router = APIRouter(
    prefix="/generated-clips",
    tags=["Generated Clips"]
)


class GeneratedClipUpdate(SQLModel):
    title: Optional[str] = None
    file_path: Optional[str] = None
    start_time: Optional[float] = Field(default=None, ge=0)
    end_time: Optional[float] = Field(default=None, ge=0)
    duration: Optional[float] = Field(default=None, ge=0)
    status: Optional[str] = None


@router.post("/", response_model=GeneratedClip)
def create_generated_clip(
    clip: GeneratedClip,
    session: Session = Depends(get_session)
):
    project = session.get(Project, clip.project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if clip.job_id is not None:
        job = session.get(ProcessingJob, clip.job_id)

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Processing job not found"
            )

        if job.project_id != clip.project_id:
            raise HTTPException(
                status_code=400,
                detail="Processing job does not belong to this project"
            )

    clip.id = None

    session.add(clip)
    session.commit()
    session.refresh(clip)

    return clip


@router.get("/", response_model=List[GeneratedClip])
def get_generated_clips(
    project_id: Optional[int] = None,
    session: Session = Depends(get_session)
):
    statement = select(GeneratedClip).order_by(
        GeneratedClip.id.desc()
    )

    if project_id is not None:
        statement = statement.where(
            GeneratedClip.project_id == project_id
        )

    return session.exec(statement).all()


@router.get("/{clip_id}/video")
def get_generated_clip_video(
    clip_id: int,
    session: Session = Depends(get_session)
):
    clip = session.get(GeneratedClip, clip_id)

    if not clip:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found"
        )

    if clip.status != "completed":
        raise HTTPException(
            status_code=409,
            detail="This clip is not ready for playback"
        )

    if not clip.file_path:
        raise HTTPException(
            status_code=404,
            detail="Clip video path not found"
        )

    stored_path = Path(clip.file_path)

    if not stored_path.is_absolute():
        raise HTTPException(
            status_code=400,
            detail="Invalid clip file path"
        )

    if stored_path.is_symlink():
        raise HTTPException(
            status_code=403,
            detail="Symbolic link access is not allowed"
        )

    try:
        expected_directory = get_generated_clips_directory(
            clip.project_id
        ).resolve(strict=True)

        resolved_path = stored_path.resolve(strict=True)

    except (OSError, RuntimeError):
        raise HTTPException(
            status_code=404,
            detail="Clip video file or directory not found"
        )

    if not expected_directory.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Generated clips directory not found"
        )

    if resolved_path.parent != expected_directory:
        raise HTTPException(
            status_code=403,
            detail="Clip file is outside the project's clips directory"
        )

    if (
        not resolved_path.is_file()
        or resolved_path.suffix.lower() != ".mp4"
    ):
        raise HTTPException(
            status_code=404,
            detail="Valid MP4 clip file not found"
        )

    return FileResponse(
        path=str(resolved_path),
        media_type="video/mp4",
        content_disposition_type="inline"
    )


@router.get("/{clip_id}", response_model=GeneratedClip)
def get_generated_clip(
    clip_id: int,
    session: Session = Depends(get_session)
):
    clip = session.get(GeneratedClip, clip_id)

    if not clip:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found"
        )

    return clip


@router.patch("/{clip_id}", response_model=GeneratedClip)
def update_generated_clip(
    clip_id: int,
    updated_data: GeneratedClipUpdate,
    session: Session = Depends(get_session)
):
    clip = session.get(GeneratedClip, clip_id)

    if not clip:
        raise HTTPException(
            status_code=404,
            detail="Generated clip not found"
        )

    update_values = updated_data.model_dump(
        exclude_unset=True
    )

    for key, value in update_values.items():
        setattr(clip, key, value)

    session.add(clip)
    session.commit()
    session.refresh(clip)

    return clip


@router.delete(
    "/{clip_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_generated_clip(
    clip_id: int,
    session: Session = Depends(get_session)
):
    # Serialize deletion against other SQLite write operations.
    tombstone = None
    original_path = None

    try:
        with engine.connect() as connection:
            connection.execute(text("BEGIN IMMEDIATE"))

            row = connection.execute(
                text("""
                    SELECT id, project_id, file_path
                    FROM generatedclip
                    WHERE id = :clip_id
                """),
                {"clip_id": clip_id}
            ).mappings().first()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Generated clip not found"
                )

            project_id = row["project_id"]
            stored_file_path = row["file_path"]

            active_job = connection.execute(
                text("""
                    SELECT id
                    FROM processingjob
                    WHERE project_id = :project_id
                      AND job_type = 'clip_rerender'
                      AND status IN ('queued', 'processing')
                    LIMIT 1
                """),
                {"project_id": project_id}
            ).first()

            if active_job:
                raise HTTPException(
                    status_code=409,
                    detail="Cannot delete a clip while it is being re-rendered."
                )

            if stored_file_path:
                original_path = Path(stored_file_path)

                if not original_path.is_absolute():
                    raise HTTPException(
                        status_code=403,
                        detail="Unsafe clip file path. Deletion was cancelled."
                    )

                if original_path.is_symlink():
                    raise HTTPException(
                        status_code=403,
                        detail="Symbolic link deletion is not allowed."
                    )

                try:
                    expected_directory = get_generated_clips_directory(
                        project_id
                    ).resolve(strict=True)

                    resolved_path = original_path.resolve(strict=True)

                except (OSError, RuntimeError):
                    # A missing file does not prevent removing its stale DB row.
                    if original_path.exists() or original_path.is_symlink():
                        raise HTTPException(
                            status_code=403,
                            detail="Clip path could not be safely verified."
                        )
                    resolved_path = None
                    expected_directory = None

                if resolved_path is not None:
                    if (
                        not expected_directory.is_dir()
                        or resolved_path.parent != expected_directory
                        or not resolved_path.is_file()
                        or resolved_path.suffix.lower() != ".mp4"
                    ):
                        raise HTTPException(
                            status_code=403,
                            detail="Clip file is outside the verified clips directory."
                        )

                    tombstone = resolved_path.with_name(
                        f".delete_{clip_id}_{uuid.uuid4().hex}.tmp"
                    )

                    os.replace(resolved_path, tombstone)

            connection.execute(
                text("DELETE FROM generatedclip WHERE id = :clip_id"),
                {"clip_id": clip_id}
            )

            connection.commit()

    except HTTPException:
        if tombstone is not None and tombstone.exists():
            try:
                os.replace(tombstone, original_path)
            except OSError:
                pass
        raise

    except Exception:
        if tombstone is not None and tombstone.exists():
            try:
                os.replace(tombstone, original_path)
            except OSError:
                pass
        raise

    finally:
        session.expire_all()

    # Database deletion is committed. Remove the quarantined video.
    if tombstone is not None and tombstone.exists():
        try:
            tombstone.unlink()
        except OSError as exc:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Clip record was deleted, but its video remains in "
                    f"the clips folder under a temporary filename: {tombstone.name}. "
                    f"Storage cleanup error: {exc}"
                )
            )

    return None
