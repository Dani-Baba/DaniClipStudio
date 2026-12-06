
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

import app.services.processing_worker_service as worker

from app.models.project import Project
from app.models.processing_job import ProcessingJob


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

SQLModel.metadata.create_all(test_engine)

# Worker ko isolated test database use karwao.
worker.engine = test_engine


with Session(test_engine) as session:

    project = Project(
        name="Worker Claim Test",
        source_type="local",
        source_path="test_video.mp4",
        status="created",
    )

    session.add(project)
    session.commit()
    session.refresh(project)

    job = ProcessingJob(
        project_id=project.id,
        job_type="transcription",
        status="queued",
        progress=0,
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    project_id = project.id
    job_id = job.id


# First worker should successfully claim the job.
first_claim = worker._claim_transcription_job(job_id)

assert first_claim == (project_id, job_id)

print("FIRST WORKER CLAIM: PASSED")


# Second worker must not claim the same job.
second_claim = worker._claim_transcription_job(job_id)

assert second_claim is None

print("DUPLICATE CLAIM REJECTION: PASSED")


# Verify database state.
with Session(test_engine) as session:

    saved_job = session.get(
        ProcessingJob,
        job_id,
    )

    assert saved_job is not None
    assert saved_job.status == "processing"
    assert saved_job.progress == 1
    assert saved_job.started_at is not None

    print("DATABASE STATUS CHECK: PASSED")
    print("Job status:", saved_job.status)
    print("Job progress:", saved_job.progress)


print("\nWORKER CLAIM TEST: PASSED")
print("Only one worker claimed the job.")
print("REAL DATABASE: NOT MODIFIED")
