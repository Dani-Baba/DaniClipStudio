
from datetime import datetime, timezone

from sqlalchemy import update

from app.database import engine
from app.models.processing_job import ProcessingJob


def recover_interrupted_jobs():
    """
    Identify jobs that were processing when the application stopped.
    Mark them as interrupted without deleting their progress.
    """

    current_time = datetime.now(timezone.utc)

    statement = (
        update(ProcessingJob)
        .where(ProcessingJob.status == "processing")
        .values(
            status="interrupted",
            interrupted_at=current_time,
            error_message=(
                "Processing was interrupted because the application "
                "stopped unexpectedly. Manual retry is required."
            )
        )
    )

    with engine.begin() as connection:
        result = connection.execute(statement)

    recovered_count = result.rowcount

    print(
        f"[RECOVERY] Interrupted jobs detected: {recovered_count}"
    )

    return recovered_count
