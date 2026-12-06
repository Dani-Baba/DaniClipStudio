
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.database import get_session
from app.models.project import Project
from app.models.processing_job import ProcessingJob

from app.services.source_metadata_service import (
    SourceValidationError,
    SourceMetadataError,
    extract_video_metadata,
)

from app.services.processing_queue_service import (
    enqueue_download_job,
)


router = APIRouter(
    prefix="/source-intake",
    tags=["Source Intake"],
)


class SourceIntakeRequest(BaseModel):
    source_url: str = Field(
        min_length=1,
        max_length=2048,
    )

    download_quality: Literal[
        "480p",
        "720p",
        "1080p",
    ] = "1080p"


@router.post("/metadata")
def get_source_metadata(request: SourceIntakeRequest):
    """
    Validate a video URL and retrieve metadata.
    This endpoint does not create a project or download a video.
    """

    try:
        metadata = extract_video_metadata(request.source_url)

        return {
            "success": True,
            "message": "Video metadata retrieved successfully.",
            "metadata": metadata,
        }

    except SourceValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except SourceMetadataError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except Exception as exc:
        print(f"[SOURCE INTAKE] Metadata error: {exc}")

        raise HTTPException(
            status_code=500,
            detail=(
                "An unexpected error occurred while "
                "processing the source."
            ),
        )


@router.post("/project")
async def create_project_from_source(
    request: SourceIntakeRequest,
    session: Session = Depends(get_session),
):
    """
    Validate a URL, create a project and download job,
    then enqueue the download automatically.
    """

    source_url = request.source_url.strip()
    download_quality = request.download_quality

    existing_project = session.exec(
        select(Project).where(
            Project.source_url == source_url
        )
    ).first()

    if existing_project:
        raise HTTPException(
            status_code=409,
            detail={
                "message": (
                    "A project with this source URL already exists."
                ),
                "project_id": existing_project.id,
                "project_name": existing_project.name,
            },
        )

    try:
        metadata = extract_video_metadata(source_url)

    except SourceValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except SourceMetadataError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except Exception as exc:
        print(f"[SOURCE INTAKE] Metadata error: {exc}")

        raise HTTPException(
            status_code=500,
            detail=(
                "An unexpected error occurred while "
                "processing the source."
            ),
        )

    project = Project(
        name=metadata["title"],
        source_type=metadata["source_type"],
        source_url=metadata["source_url"],
        status="created",
    )

    try:
        session.add(project)
        session.flush()

        download_job = ProcessingJob(
            project_id=project.id,
            job_type="download",
            status="queued",
            progress=0,
            download_quality=download_quality,
        )

        session.add(download_job)
        session.commit()

        session.refresh(project)
        session.refresh(download_job)

    except Exception as exc:
        session.rollback()

        print(
            f"[SOURCE INTAKE] Database error: {exc}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to save the project and download job."
            ),
        )

    try:
        await enqueue_download_job(download_job.id)

    except Exception as exc:
        print(
            f"[SOURCE INTAKE] Download job "
            f"{download_job.id} saved but not enqueued: {exc}"
        )

        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Project and download job were saved, "
                    "but the background queue is unavailable. "
                    "The job will be restored when the "
                    "application restarts."
                ),
                "project_id": project.id,
                "job_id": download_job.id,
                "download_quality": download_quality,
            },
        )

    return {
        "success": True,
        "message": (
            "Project created and source download queued successfully."
        ),
        "project": {
            "id": project.id,
            "name": project.name,
            "source_type": project.source_type,
            "source_url": project.source_url,
            "status": project.status,
            "created_at": project.created_at,
        },
        "download_job": {
            "id": download_job.id,
            "project_id": download_job.project_id,
            "job_type": download_job.job_type,
            "status": download_job.status,
            "progress": download_job.progress,
            "download_quality": download_job.download_quality,
        },
        "metadata": metadata,
    }
