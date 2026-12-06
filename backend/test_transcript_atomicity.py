
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine, select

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


with Session(test_engine) as session:

    project = Project(
        name="Atomicity Test",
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


# Simulate a transaction containing transcript,
# transcript words and job completion.
try:

    with Session(test_engine) as session:

        transcript = save_original_transcript(
            session,
            project_id=project_id,
            job_id=job_id,
            words=[
                {
                    "word_index": 0,
                    "word": "Atomic",
                    "start_time": 0.0,
                    "end_time": 0.5,
                    "chunk_index": 1,
                },
                {
                    "word_index": 1,
                    "word": "test",
                    "start_time": 0.6,
                    "end_time": 1.0,
                    "chunk_index": 1,
                },
            ],
            audio_duration=2.0,
            full_text="Atomic test",
            commit=False,
        )

        job = session.get(
            ProcessingJob,
            job_id,
        )

        job.status = "completed"
        job.progress = 100

        session.add(job)

        # Simulate a failure before the final commit.
        raise RuntimeError("Simulated completion failure")

except RuntimeError as exc:

    assert str(exc) == "Simulated completion failure"

    print("SIMULATED FAILURE: PASSED")


# Verify nothing was committed.
with Session(test_engine) as session:

    transcripts = session.exec(
        select(OriginalTranscript).where(
            OriginalTranscript.job_id == job_id
        )
    ).all()

    words = session.exec(
        select(TranscriptWord)
    ).all()

    saved_job = session.get(
        ProcessingJob,
        job_id,
    )

    assert len(transcripts) == 0
    assert len(words) == 0

    assert saved_job.status == "processing"
    assert saved_job.progress == 85

    print("TRANSCRIPT ROLLBACK: PASSED")
    print("WORD ROLLBACK: PASSED")
    print("JOB STATUS ROLLBACK: PASSED")


print("\nATOMIC TRANSACTION TEST: PASSED")
print("No partial transcript was saved.")
print("REAL DATABASE: NOT MODIFIED")
