
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field as PydanticField
from sqlmodel import Session

from app.database import get_session
from app.services.render_template_storage_service import (
    create_custom_template,
    delete_custom_template,
    get_default_template_id,
    get_template,
    list_all_templates,
    set_default_template,
    update_custom_template,
)


router = APIRouter(
    prefix="/render-templates",
    tags=["Render Templates"],
)


class TemplateCreate(BaseModel):
    name: str = PydanticField(min_length=1, max_length=40)
    description: str = PydanticField(default="", max_length=200)
    config: dict[str, Any] = PydanticField(default_factory=dict)


class TemplateUpdate(BaseModel):
    name: Optional[str] = PydanticField(default=None, max_length=40)
    description: Optional[str] = PydanticField(default=None, max_length=200)
    config: Optional[dict[str, Any]] = None


@router.get("/")
def get_templates(session: Session = Depends(get_session)):
    return {
        "templates": list_all_templates(session),
        "default_template_id": get_default_template_id(session),
    }


@router.get("/{template_id}")
def get_template_details(
    template_id: str,
    session: Session = Depends(get_session),
):
    template = get_template(session, template_id)

    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found.",
        )

    return template


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_template(
    data: TemplateCreate,
    session: Session = Depends(get_session),
):
    try:
        return create_custom_template(
            session=session,
            name=data.name,
            description=data.description,
            config=data.config,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.patch("/{template_id}")
def edit_template(
    template_id: str,
    data: TemplateUpdate,
    session: Session = Depends(get_session),
):
    existing = get_template(session, template_id)

    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found.",
        )

    if not template_id.startswith("custom_"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Built-in templates cannot be edited.",
        )

    try:
        return update_custom_template(
            session=session,
            template_id=template_id,
            name=data.name if data.name is not None else existing["name"],
            description=(
                data.description
                if data.description is not None
                else existing.get("description", "")
            ),
            config=(
                data.config
                if data.config is not None
                else existing.get("config", {})
            ),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete("/{template_id}")
def remove_template(
    template_id: str,
    session: Session = Depends(get_session),
):
    if get_template(session, template_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found.",
        )

    if not template_id.startswith("custom_"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Built-in templates cannot be deleted.",
        )

    try:
        delete_custom_template(session, template_id)
        return {"success": True, "deleted_template_id": template_id}
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.put("/default/{template_id}")
def choose_default_template(
    template_id: str,
    session: Session = Depends(get_session),
):
    try:
        set_default_template(session, template_id)
        return {
            "success": True,
            "default_template_id": get_default_template_id(session),
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
