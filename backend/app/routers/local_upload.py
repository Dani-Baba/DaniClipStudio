
import uuid
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlmodel import Session

from app.database import get_session
from app.models.project import Project
from app.services.storage_service import (
    ensure_project_storage,
    get_project_directory,
)
from app.services.project_thumbnail_service import (
    generate_project_thumbnail,
)


router = APIRouter(
    prefix="/local-upload",
    tags=["Local Video Upload"],
)

logger = logging.getLogger(__name__)

# Maximum upload size: 5 GB
MAX_UPLOAD_SIZE = 5 * 1024 * 1024 * 1024

# Read video in small chunks instead of loading it all into RAM.
UPLOAD_CHUNK_SIZE = 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".webm",
    ".m4v",
    ".avi",
}


@router.post("/projects/")
async def create_project_with_video_upload(
    project_name: str = Form(...),
    description: Optional[str] = Form(default=None),
    video: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    """
    Create a local-video project and safely save its source file.
    Thumbnail generation is best-effort and never blocks a
    successful video upload.
    """

    project_name = project_name.strip()

    if not project_name:
        raise HTTPException(
            status_code=400,
            detail="Project name cannot be empty.",
        )

    if len(project_name) > 200:
        raise HTTPException(
            status_code=400,
            detail="Project name cannot exceed 200 characters.",
        )

    original_filename = Path(video.filename or "").name
    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported video format. Allowed formats: "
                "MP4, MOV, MKV, WEBM, M4V and AVI."
            ),
        )

    project = None
    project_directory = None
    temporary_file = None
    final_file = None

    try:
        # Create the project record first to obtain its database ID.
        project = Project(
            name=project_name,
            description=description.strip() if description else None,
            source_type="local",
            source_path=None,
            status="created",
        )

        session.add(project)
        session.commit()
        session.refresh(project)

        # Create the standard project storage directories.
        directories = ensure_project_storage(project.id)

        source_directory = directories["project"] / "source"
        source_directory.mkdir(parents=True, exist_ok=True)

        project_directory = get_project_directory(project.id)

        # Generate a safe unique filename.
        safe_filename = f"source_{uuid.uuid4().hex}{extension}"

        final_file = source_directory / safe_filename
        temporary_file = source_directory / (
            f".upload_{uuid.uuid4().hex}.tmp"
        )

        total_size = 0

        # Stream the upload to disk with a size limit.
        with temporary_file.open("wb") as output_file:
            while True:
                chunk = await video.read(UPLOAD_CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Video exceeds the maximum upload size of 5 GB.",
                    )

                output_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded video file is empty.",
            )

        # Atomically move the completed upload into its final location.
        temporary_file.replace(final_file)
        temporary_file = None

        # Save the final source path in the project database record.
        project.source_path = str(final_file.resolve())

        session.add(project)
        session.commit()
        session.refresh(project)

        # Generate a persistent thumbnail after upload is committed.
        # Failure here must never turn a successful upload into an error.
        try:
            thumbnail_path = generate_project_thumbnail(
                project.id,
                final_file,
            )

            if thumbnail_path is not None:
                project.thumbnail_path = str(thumbnail_path.resolve())

                session.add(project)
                session.commit()
                session.refresh(project)

                logger.info(
                    "[LOCAL UPLOAD] Project %s thumbnail saved.",
                    project.id,
                )

        except Exception:
            session.rollback()

            logger.exception(
                "[LOCAL UPLOAD] Thumbnail generation failed for project %s.",
                project.id,
            )

        return {
            "success": True,
            "message": "Local video uploaded and project created successfully.",
            "project": {
                "id": project.id,
                "name": project.name,
                "source_type": project.source_type,
                "source_path": project.source_path,
                "thumbnail_path": project.thumbnail_path,
                "status": project.status,
                "created_at": project.created_at,
            },
            "video": {
                "filename": original_filename,
                "stored_filename": safe_filename,
                "size_bytes": total_size,
                "size_mb": round(total_size / (1024 * 1024), 2),
            },
        }

    except HTTPException:
        session.rollback()

        if temporary_file and temporary_file.exists():
            temporary_file.unlink()

        if final_file and final_file.exists():
            final_file.unlink()

        if project is not None:
            session.delete(project)
            session.commit()

        raise

    except Exception as exc:
        session.rollback()

        if temporary_file and temporary_file.exists():
            temporary_file.unlink()

        if final_file and final_file.exists():
            final_file.unlink()

        if project is not None:
            session.delete(project)
            session.commit()

        logger.exception("[LOCAL UPLOAD] Upload failed: %s", exc)

        raise HTTPException(
            status_code=500,
            detail="Video upload failed. Please try again.",
        )

    finally:
        await video.close()
