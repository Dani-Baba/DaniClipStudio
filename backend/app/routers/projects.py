
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlmodel import Session, select

from app.database import engine, get_session
from app.models.project import Project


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


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_project(project_id: int):
    """
    Safely delete a project and its dependent database records.

    Active jobs are protected.
    Original and generated video files are never deleted.
    BEGIN IMMEDIATE prevents a concurrent worker from claiming
    a queued job while this deletion transaction is running.
    """

    with engine.connect() as connection:
        try:
            # Acquire SQLite write lock before checking job status.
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
                    detail="Project not found"
                )

            active_job = connection.execute(
                text("""
                    SELECT id, status
                    FROM processingjob
                    WHERE project_id = :project_id
                    AND status IN ('queued', 'processing')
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

            # 1. Remove editable caption tracks.
            connection.execute(
                text("""
                    DELETE FROM captiontrack
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            # 2. Remove transcript words before transcripts.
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

            # 3. Remove generated clip database records.
            connection.execute(
                text("""
                    DELETE FROM generatedclip
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            # 4. Remove original transcript records.
            connection.execute(
                text("""
                    DELETE FROM originaltranscript
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            # 5. Remove project generation settings.
            connection.execute(
                text("""
                    DELETE FROM projectgenerationsettings
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            # 6. Remove processing job records.
            connection.execute(
                text("""
                    DELETE FROM processingjob
                    WHERE project_id = :project_id
                """),
                {"project_id": project_id}
            )

            # 7. Remove the project itself.
            connection.execute(
                text("""
                    DELETE FROM project
                    WHERE id = :project_id
                """),
                {"project_id": project_id}
            )

            # Commit all database changes together.
            connection.commit()

            return None

        except Exception:
            connection.rollback()
            raise
