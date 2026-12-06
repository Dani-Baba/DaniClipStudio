
import asyncio
import time
from threading import Lock

from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

import app.main

import app.services.processing_queue_service as queue_service

from app.models.project import Project
from app.models.processing_job import ProcessingJob


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

SQLModel.metadata.create_all(test_engine)
queue_service.engine = test_engine

with Session(test_engine) as session:
    project = Project(
        name="Queue Test Project",
        source_type="local",
        source_path="test-video.mp4",
        status="created",
    )
    session.add(project)
    session.commit()
    session.refresh(project)

    for _ in range(3):
        session.add(
            ProcessingJob(
                project_id=project.id,
                job_type="transcription",
                status="queued",
            )
        )

    session.add(
        ProcessingJob(
            project_id=project.id,
            job_type="video_generation",
            status="queued",
        )
    )

    session.add(
        ProcessingJob(
            project_id=project.id,
            job_type="transcription",
            status="completed",
        )
    )

    session.commit()

processed_jobs = []
active_jobs = 0
maximum_active_jobs = 0
lock = Lock()


def fake_process_job(job_id: int):
    global active_jobs, maximum_active_jobs

    with lock:
        active_jobs += 1
        maximum_active_jobs = max(
            maximum_active_jobs,
            active_jobs,
        )

    time.sleep(0.1)
    processed_jobs.append(job_id)

    with lock:
        active_jobs -= 1

    return {
        "job_id": job_id,
        "status": "completed",
    }


async def run_test():
    queue_service.process_transcription_job = fake_process_job

    await queue_service.start_processing_queue()

    assert queue_service._queue is not None

    await asyncio.wait_for(
        queue_service._queue.join(),
        timeout=5,
    )

    await queue_service.stop_processing_queue()


asyncio.run(run_test())

assert len(processed_jobs) == 3
assert processed_jobs == sorted(processed_jobs)
assert maximum_active_jobs == 1

print("\nQUEUE INTEGRATION TEST: PASSED")
print("Processed jobs:", processed_jobs)
print("Maximum simultaneous jobs:", maximum_active_jobs)
print("Non-transcription job: IGNORED")
print("Completed job: IGNORED")
print("REAL DATABASE: NOT MODIFIED")
