
"""DaniClip Studio - Render configuration resolver.

Resolves built-in and user-created templates into validated,
independent render configuration snapshots.
"""

from copy import deepcopy
import json
from typing import Any, Optional

from sqlmodel import Session, select
from app.models.project_generation_settings import ProjectGenerationSettings

from app.services.render_preset_service import (
    DEFAULT_RENDER_CONFIG,
    clean_render_config,
    get_builtin_template,
    resolve_builtin_template,
)

from app.services.render_template_storage_service import (
    get_default_template_id,
    get_template,
)


def resolve_render_config(
    session: Session,
    template_id: Optional[str] = None,
    overrides: Optional[dict[str, Any]] = None,
    project_id: Optional[int] = None,
) -> dict[str, Any]:
    """Resolve a template and return a validated render configuration.

    Resolution order:
    1. Explicit template ID.
    2. Saved default template ID.
    3. DaniClip built-in default.

    Overrides are applied to a copy and never mutate the stored template.
    """
    selected_id = template_id

    if not selected_id:
        selected_id = get_default_template_id(session)

    if not selected_id:
        selected_id = "daniclip_default"

    template = get_template(session, selected_id)

    if template is None:
        # Built-in templates are resolved directly if not present
        # in the custom template storage.
        builtin = get_builtin_template(selected_id)

        if builtin is None:
            raise ValueError(
                f"Render template '{selected_id}' was not found."
            )

        config = deepcopy(builtin["config"])
        resolved_id = builtin["id"]

    else:
        config = deepcopy(template["config"])
        resolved_id = template["id"]

    if not isinstance(config, dict):
        raise ValueError("Template configuration must be an object.")

    if project_id is not None:
        statement = select(ProjectGenerationSettings).where(
            ProjectGenerationSettings.project_id == project_id
        )
        project_settings = session.exec(statement).first()

        if project_settings and project_settings.render_config_json:
            project_config = json.loads(
                project_settings.render_config_json
            )

            if not isinstance(project_config, dict):
                raise ValueError(
                    "Saved project render configuration must be an object."
                )

            if project_config:
                config = _deep_merge(config, project_config)

    # Apply only known top-level render configuration overrides.
    if overrides is not None:
        if not isinstance(overrides, dict):
            raise ValueError("Render overrides must be an object.")

        config = _deep_merge(config, overrides)

    validated = clean_render_config(config)

    # Keep the resolved template identity with the snapshot.
    validated["template_id"] = resolved_id

    return deepcopy(validated)


def _deep_merge(
    original: dict[str, Any],
    overrides: dict[str, Any],
) -> dict[str, Any]:
    """Merge nested dictionaries without mutating either input."""
    result = deepcopy(original)

    allowed_keys = set(DEFAULT_RENDER_CONFIG)

    unknown = set(overrides) - allowed_keys

    if unknown:
        names = ", ".join(sorted(str(key) for key in unknown))
        raise ValueError(
            f"Unsupported render configuration fields: {names}"
        )

    for key, value in overrides.items():
        if (
            isinstance(value, dict)
            and isinstance(result.get(key), dict)
        ):
            result[key] = _deep_merge_nested(
                result[key],
                value,
            )
        else:
            result[key] = deepcopy(value)

    return result


def _deep_merge_nested(
    original: dict[str, Any],
    overrides: dict[str, Any],
) -> dict[str, Any]:
    """Merge nested configuration sections without mutation."""
    result = deepcopy(original)

    for key, value in overrides.items():
        if (
            isinstance(value, dict)
            and isinstance(result.get(key), dict)
        ):
            result[key] = _deep_merge_nested(
                result[key],
                value,
            )
        else:
            result[key] = deepcopy(value)

    return result


def resolve_builtin_render_config(
    template_id: Optional[str] = None,
) -> dict[str, Any]:
    """Resolve and validate a built-in template without a database."""
    config = resolve_builtin_template(
        template_id or "daniclip_default"
    )

    return deepcopy(clean_render_config(config))


def get_render_config_snapshot(
    session: Session,
    template_id: Optional[str] = None,
    project_id: Optional[int] = None,
) -> dict[str, Any]:
    """Return a complete independent snapshot for a generation job."""
    return resolve_render_config(
        session=session,
        template_id=template_id,
        project_id=project_id,
    )
