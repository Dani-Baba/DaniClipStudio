
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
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
def delete_project(
    project_id: int,
    session: Session = Depends(get_session)
):
    project = session.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    session.delete(project)
    session.commit()

    return None
