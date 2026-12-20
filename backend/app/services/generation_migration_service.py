
from sqlalchemy import inspect

from app.database import engine


GENERATION_COLUMNS = {
    "projectgenerationsettings": {
        "captions_enabled": "BOOLEAN NOT NULL DEFAULT 1",
        "caption_style": "VARCHAR NOT NULL DEFAULT 'default'",
        "layout_template": "VARCHAR NOT NULL DEFAULT 'auto_detect'",
            "render_config_json": "VARCHAR NOT NULL DEFAULT '{}'",
        "export_quality": "VARCHAR NOT NULL DEFAULT '1080p'",
    },
    "generatedclip": {
        "description": "VARCHAR",
        "tags_json": "VARCHAR NOT NULL DEFAULT '[]'",
        "captions_enabled": "BOOLEAN NOT NULL DEFAULT 1",
        "caption_style": "VARCHAR NOT NULL DEFAULT 'default'",
        "layout_template": "VARCHAR NOT NULL DEFAULT 'auto_detect'",
        "video_format": "VARCHAR NOT NULL DEFAULT '9:16'",
        "export_quality": "VARCHAR NOT NULL DEFAULT '1080p'",
        "render_settings_json": "VARCHAR NOT NULL DEFAULT '{}'",
    },
}


def migrate_generation_database() -> dict:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    results = {}

    with engine.begin() as connection:
        for table_name, columns in GENERATION_COLUMNS.items():

            if table_name not in existing_tables:
                raise RuntimeError(
                    f"Required database table not found: {table_name}"
                )

            existing_columns = {
                column["name"]
                for column in inspect(engine).get_columns(table_name)
            }

            added = []

            for column_name, definition in columns.items():
                if column_name in existing_columns:
                    continue

                connection.exec_driver_sql(
                    f'ALTER TABLE "{table_name}" '
                    f'ADD COLUMN "{column_name}" {definition}'
                )

                added.append(column_name)

            results[table_name] = {
                "added_columns": added,
                "status": "checked",
            }

    return results
