
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.database import get_session
from app.models.project import Project

from app.services.source_metadata_service import (
    SourceValidationError,
    SourceMetadataError,
    extract_video_metadata,
)


router = APIRouter(
    prefix="/source-intake",
    tags=["Source Intake"]
)


class SourceIntakeRequest(BaseModel):
    source_url: str = Field(
        min_length=1,
        max_length=2048
    )


@router.post("/metadata")
def get_source_metadata(request: SourceIntakeRequest):
    """
    Validate a video URL and retrieve its metadata.
    This endpoint does not download or process the video.
    """

    try:
        metadata = extract_video_metadata(request.source_url)

        return {
            "success": True,
            "message": "Video metadata retrieved successfully.",
            "metadata": metadata
        }

    except SourceValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except SourceMetadataError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the source."
        )


@router.post("/project")
def create_project_from_source(
    request: SourceIntakeRequest,
    session: Session = Depends(get_session)
):
    """
    Retrieve source metadata and automatically create a project.
    The project name is generated from the video title.
    """

    source_url = request.source_url.strip()

    existing_project = session.exec(
        select(Project).where(
            Project.source_url == source_url
        )
    ).first()

    if existing_project:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "A project with this source URL already exists.",
                "project_id": existing_project.id,
                "project_name": existing_project.name
            }
        )

    try:
        metadata = extract_video_metadata(source_url)

    except SourceValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except SourceMetadataError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the source."
        )

    project = Project(
        name=metadata["title"],
        source_type=metadata["source_type"],
        source_url=metadata["source_url"],
        status="created"
    )

    try:
        session.add(project)
        session.commit()
        session.refresh(project)

    except Exception:
        session.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save the project to the database."
        )

    return {
        "success": True,
        "message": "Project created successfully.",
        "project": {
            "id": project.id,
            "name": project.name,
            "source_type": project.source_type,
            "source_url": project.source_url,
            "status": project.status,
            "created_at": project.created_at
        },
        "metadata": metadata
    }
