
from pathlib import Path
from unittest.mock import patch

from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

import app.main

import app.services.processing_worker_service as worker

from app.models.project import Project
from app.models.processing_job import ProcessingJob


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

SQLModel.metadata.create_all(test_engine)
worker.engine = test_engine

source_file = Path("requirements.txt").resolve()

with Session(test_engine) as session:
    project = Project(
        name="Worker Failure Test",
        source_type="local",
        source_path=str(source_file),
        status="created",
    )

    session.add(project)
    session.commit()
    session.refresh(project)

    job = ProcessingJob(
        project_id=project.id,
        job_type="transcription",
        status="queued",
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    job_id = job.id


with (
    patch.object(worker, "ensure_project_storage"),
    patch.object(
        worker,
        "extract_project_audio",
        side_effect=RuntimeError("Simulated FFmpeg failure"),
    ),
):
    result = worker.process_transcription_job(job_id)


with Session(test_engine) as session:
    saved_job = session.get(ProcessingJob, job_id)

assert result["status"] == "failed"
assert saved_job.status == "failed"
assert "Simulated FFmpeg failure" in saved_job.error_message
assert saved_job.completed_at is not None

print("\nWORKER FAILURE TEST: PASSED")
print("Job status:", saved_job.status)
print("Error:", saved_job.error_message)
print("Completion timestamp:", saved_job.completed_at)
print("REAL DATABASE: NOT MODIFIED")
