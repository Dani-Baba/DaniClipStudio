
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine, select

import app.services.processing_worker_service as worker

from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord

from app.services.transcript_service import save_original_transcript


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

SQLModel.metadata.create_all(test_engine)

# Use isolated database for this test only.
worker.engine = test_engine


with Session(test_engine) as session:

    project = Project(
        name="Transcript Recovery Test",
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
        status="processing",
        progress=85,
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    project_id = project.id
    job_id = job.id

    # Save a real original transcript using the service.
    transcript = save_original_transcript(
        session,
        project_id=project_id,
        job_id=job_id,
        words=[
            {
                "word_index": 0,
                "word": "Hello",
                "start_time": 0.0,
                "end_time": 0.5,
                "chunk_index": 1,
            },
            {
                "word_index": 1,
                "word": "world.",
                "start_time": 0.6,
                "end_time": 1.2,
                "chunk_index": 1,
            },
        ],
        audio_duration=2.0,
        full_text="Hello world.",
        language="en",
        engine="sherpa-onnx",
        model_name="test-model",
        model_version="test-version",
    )

    transcript_id = transcript.id

print("ORIGINAL TRANSCRIPT CREATION: PASSED")


# Simulate recovery after transcript was saved
# but before the job was marked completed.
recovery_result = worker._reconcile_existing_transcript(job_id)

assert recovery_result is not None
assert recovery_result["status"] == "completed"
assert recovery_result["job_id"] == job_id
assert recovery_result["project_id"] == project_id
assert recovery_result["transcript_id"] == transcript_id
assert recovery_result["recovered_existing_transcript"] is True

print("EXISTING TRANSCRIPT RECOVERY: PASSED")


# Verify final database state.
with Session(test_engine) as session:

    saved_job = session.get(
        ProcessingJob,
        job_id,
    )

    saved_transcript = session.get(
        OriginalTranscript,
        transcript_id,
    )

    saved_words = session.exec(
        select(TranscriptWord).where(
            TranscriptWord.transcript_id == transcript_id
        )
    ).all()

    assert saved_job is not None
    assert saved_job.status == "completed"
    assert saved_job.progress == 100
    assert saved_job.completed_at is not None

    assert saved_transcript is not None
    assert saved_transcript.full_text == "Hello world."
    assert len(saved_words) == 2

    print("JOB COMPLETION CHECK: PASSED")
    print("Transcript preservation: PASSED")
    print("Saved words:", len(saved_words))
    print("Job status:", saved_job.status)


print("\nTRANSCRIPT RECOVERY TEST: PASSED")
print("Existing transcript was preserved.")
print("No new transcription was required.")
print("REAL DATABASE: NOT MODIFIED")
