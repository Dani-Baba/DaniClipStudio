
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, SQLModel, Field, select

from app.database import get_session
from app.models.app_settings import AppSettings


router = APIRouter(
    prefix="/app-settings",
    tags=["App Settings"]
)


class AppSettingUpdate(SQLModel):
    setting_value: Optional[str] = None


@router.get("/", response_model=List[AppSettings])
def get_all_settings(
    session: Session = Depends(get_session)
):
    statement = select(AppSettings).order_by(
        AppSettings.id.desc()
    )

    return session.exec(statement).all()


@router.get("/{setting_key}", response_model=AppSettings)
def get_setting(
    setting_key: str,
    session: Session = Depends(get_session)
):
    statement = select(AppSettings).where(
        AppSettings.setting_key == setting_key
    )

    setting = session.exec(statement).first()

    if not setting:
        raise HTTPException(
            status_code=404,
            detail="Setting not found"
        )

    return setting


@router.put("/{setting_key}", response_model=AppSettings)
def save_setting(
    setting_key: str,
    updated_data: AppSettingUpdate,
    session: Session = Depends(get_session)
):
    statement = select(AppSettings).where(
        AppSettings.setting_key == setting_key
    )

    setting = session.exec(statement).first()

    if setting:
        setting.setting_value = updated_data.setting_value
        setting.updated_at = datetime.now(timezone.utc)
    else:
        setting = AppSettings(
            setting_key=setting_key,
            setting_value=updated_data.setting_value
        )

    session.add(setting)
    session.commit()
    session.refresh(setting)

    return setting


@router.delete(
    "/{setting_key}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_setting(
    setting_key: str,
    session: Session = Depends(get_session)
):
    statement = select(AppSettings).where(
        AppSettings.setting_key == setting_key
    )

    setting = session.exec(statement).first()

    if not setting:
        raise HTTPException(
            status_code=404,
            detail="Setting not found"
        )

    session.delete(setting)
    session.commit()

    return None
