
import json
import re
import uuid
from copy import deepcopy
from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.app_settings import AppSettings
from app.services.render_preset_service import (
    clean_render_config,
    get_builtin_template,
    list_builtin_templates,
)


TEMPLATES_KEY = "render_custom_templates_v1"
DEFAULT_TEMPLATE_KEY = "render_default_template_id"
DEFAULT_TEMPLATE_ID = "daniclip_default"
MAX_CUSTOM_TEMPLATES = 30


def _get_setting(session: Session, key: str):
    statement = select(AppSettings).where(
        AppSettings.setting_key == key
    )
    setting = session.exec(statement).first()
    return setting.setting_value if setting else None


def _save_setting(session: Session, key: str, value: str):
    statement = select(AppSettings).where(
        AppSettings.setting_key == key
    )
    setting = session.exec(statement).first()

    if setting:
        setting.setting_value = value
        setting.updated_at = datetime.now(timezone.utc)
    else:
        setting = AppSettings(
            setting_key=key,
            setting_value=value,
        )

    session.add(setting)


def _load_custom_templates(session: Session):
    raw = _get_setting(session, TEMPLATES_KEY)

    if not raw:
        return []

    try:
        templates = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(
            "Saved custom templates data is invalid."
        ) from exc

    if not isinstance(templates, list):
        raise ValueError(
            "Saved custom templates data must be a list."
        )

    return templates


def _clean_name(value):
    if not isinstance(value, str):
        raise ValueError("Template name must be text.")

    value = re.sub(r"[\x00-\x1f\x7f]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()

    if not value:
        raise ValueError("Template name cannot be empty.")

    return value[:40]


def _clean_description(value):
    if value is None:
        return ""

    if not isinstance(value, str):
        raise ValueError("Template description must be text.")

    value = re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]",
        "",
        value,
    )
    return value.strip()[:200]


def _clean_template_config(config, template_id):
    if not isinstance(config, dict):
        raise ValueError("Template config must be an object.")

    cleaned = deepcopy(config)
    cleaned["template_id"] = template_id

    return clean_render_config(cleaned)


def list_custom_templates(session: Session):
    return deepcopy(_load_custom_templates(session))


def list_all_templates(session: Session):
    builtins = list_builtin_templates()
    custom = list_custom_templates(session)

    return builtins + custom


def get_template(session: Session, template_id: str):
    builtin = get_builtin_template(template_id)

    if builtin:
        return builtin

    for template in _load_custom_templates(session):
        if template.get("id") == template_id:
            return deepcopy(template)

    return None


def create_custom_template(
    session: Session,
    name: str,
    description: str = "",
    config: dict | None = None,
):
    templates = _load_custom_templates(session)

    if len(templates) >= MAX_CUSTOM_TEMPLATES:
        raise ValueError(
            f"Maximum {MAX_CUSTOM_TEMPLATES} custom templates allowed."
        )

    template_id = "custom_" + uuid.uuid4().hex[:12]

    cleaned = {
        "id": template_id,
        "name": _clean_name(name),
        "description": _clean_description(description),
        "builtin": False,
        "config": _clean_template_config(
            config or {},
            template_id,
        ),
    }

    templates.append(cleaned)

    try:
        _save_setting(
            session,
            TEMPLATES_KEY,
            json.dumps(templates),
        )
        session.commit()
    except Exception:
        session.rollback()
        raise

    return deepcopy(cleaned)


def update_custom_template(
    session: Session,
    template_id: str,
    name: str,
    description: str = "",
    config: dict | None = None,
):
    if get_builtin_template(template_id):
        raise ValueError(
            "Built-in templates cannot be edited."
        )

    templates = _load_custom_templates(session)

    for index, template in enumerate(templates):
        if template.get("id") != template_id:
            continue

        updated = {
            "id": template_id,
            "name": _clean_name(name),
            "description": _clean_description(description),
            "builtin": False,
            "config": _clean_template_config(
                config if config is not None
                else template.get("config", {}),
                template_id,
            ),
        }

        templates[index] = updated

        try:
            _save_setting(
                session,
                TEMPLATES_KEY,
                json.dumps(templates),
            )
            session.commit()
        except Exception:
            session.rollback()
            raise

        return deepcopy(updated)

    raise ValueError("Custom template not found.")


def delete_custom_template(session: Session, template_id: str):
    if get_builtin_template(template_id):
        raise ValueError(
            "Built-in templates cannot be deleted."
        )

    templates = _load_custom_templates(session)

    updated = [
        item for item in templates
        if item.get("id") != template_id
    ]

    if len(updated) == len(templates):
        raise ValueError("Custom template not found.")

    try:
        _save_setting(
            session,
            TEMPLATES_KEY,
            json.dumps(updated),
        )

        if _get_setting(session, DEFAULT_TEMPLATE_KEY) == template_id:
            _save_setting(
                session,
                DEFAULT_TEMPLATE_KEY,
                DEFAULT_TEMPLATE_ID,
            )

        session.commit()
    except Exception:
        session.rollback()
        raise


def get_default_template_id(session: Session):
    selected = _get_setting(session, DEFAULT_TEMPLATE_KEY)

    if selected and get_template(session, selected):
        return selected

    return DEFAULT_TEMPLATE_ID


def set_default_template(session: Session, template_id: str):
    if not get_template(session, template_id):
        raise ValueError("Template not found.")

    try:
        _save_setting(
            session,
            DEFAULT_TEMPLATE_KEY,
            template_id,
        )
        session.commit()
    except Exception:
        session.rollback()
        raise

    return template_id
