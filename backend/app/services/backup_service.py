
import asyncio
import sqlite3
from datetime import datetime
from pathlib import Path

from app.database import DATABASE_FILE, DATA_DIRECTORY


# Automatic backup configuration
AUTO_BACKUP_DIRECTORY = (
    DATA_DIRECTORY / "backups" / "automatic"
)

MAX_AUTO_BACKUPS = 7
BACKUP_INTERVAL_SECONDS = 24 * 60 * 60


def create_automatic_backup():
    """
    Create and verify an automatic SQLite database backup.
    Keep only the latest seven automatic backups.
    """

    AUTO_BACKUP_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_file = (
        AUTO_BACKUP_DIRECTORY
        / f"auto_backup_{timestamp}.db"
    )

    source_connection = None
    destination_connection = None

    try:
        source_connection = sqlite3.connect(
            DATABASE_FILE,
            timeout=30
        )

        destination_connection = sqlite3.connect(
            backup_file,
            timeout=30
        )

        source_connection.backup(destination_connection)

        destination_connection.close()
        destination_connection = None

        source_connection.close()
        source_connection = None

        # Verify backup integrity
        verification_connection = sqlite3.connect(
            backup_file
        )

        try:
            integrity = verification_connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            foreign_key_errors = (
                verification_connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()
            )

            if integrity != "ok":
                raise RuntimeError(
                    f"Backup integrity check failed: {integrity}"
                )

            if foreign_key_errors:
                raise RuntimeError(
                    "Backup contains foreign key violations"
                )

        finally:
            verification_connection.close()

        # Retain only the latest seven automatic backups
        automatic_backups = sorted(
            AUTO_BACKUP_DIRECTORY.glob("auto_backup_*.db"),
            key=lambda file: file.stat().st_mtime,
            reverse=True
        )

        for old_backup in automatic_backups[MAX_AUTO_BACKUPS:]:
            old_backup.unlink()

        print(
            f"[BACKUP] Automatic backup created: {backup_file}"
        )

        return backup_file

    except Exception:
        if destination_connection is not None:
            destination_connection.close()

        if source_connection is not None:
            source_connection.close()

        if backup_file.exists():
            backup_file.unlink()

        raise


def ensure_recent_automatic_backup():
    """
    Create a startup backup if no backup exists
    within the last 24 hours.
    """

    AUTO_BACKUP_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    existing_backups = list(
        AUTO_BACKUP_DIRECTORY.glob("auto_backup_*.db")
    )

    if existing_backups:
        latest_backup = max(
            existing_backups,
            key=lambda file: file.stat().st_mtime
        )

        backup_age = (
            datetime.now().timestamp()
            - latest_backup.stat().st_mtime
        )

        if backup_age < BACKUP_INTERVAL_SECONDS:
            print(
                "[BACKUP] Recent automatic backup already exists."
            )
            return None

    return create_automatic_backup()


async def automatic_backup_scheduler():
    """
    Run automatic backups every 24 hours
    while the application is running.
    """

    print("[BACKUP] Automatic backup scheduler started.")

    while True:
        await asyncio.sleep(BACKUP_INTERVAL_SECONDS)

        try:
            await asyncio.to_thread(
                create_automatic_backup
            )

        except Exception as error:
            print(
                f"[BACKUP ERROR] Automatic backup failed: {error}"
            )
