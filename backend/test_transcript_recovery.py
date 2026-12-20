
from pathlib import Path
from unittest.mock import patch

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
worker.engine = test_engine

# Create a real temporary source file for this isolated test.
source_path = Path("_transcript_recovery_test_video.mp4")
source_path.write_bytes(b"isolated-test-video")

try:
    with Session(test_engine) as session:
        project = Project(
            name="Transcript Recovery Test",
            source_type="local",
            source_path=str(source_path.resolve()),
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

    # Verify the existing transcript can be retrieved.
    existing = worker._get_existing_transcript(job_id)

    assert existing is not None
    assert existing["transcript_id"] == transcript_id
    assert existing["full_text"] == "Hello world."
    assert existing["recovered_existing_transcript"] is True

    print("EXISTING TRANSCRIPT RETRIEVAL: PASSED")

    # Ensure ASR/audio extraction are skipped.
    # Visual analysis and fusion must still execute.
    with (
        patch.object(
            worker,
            "extract_project_audio",
            side_effect=AssertionError("Audio extraction should be skipped."),
        ) as mock_extract,
        patch.object(
            worker,
            "prepare_project_audio_chunks",
            side_effect=AssertionError("Chunk preparation should be skipped."),
        ) as mock_chunks,
        patch.object(
            worker,
            "transcribe_project_audio_chunks",
            side_effect=AssertionError("ASR should be skipped."),
        ) as mock_asr,
        patch.object(
            worker,
            "analyze_video",
            return_value={"status": "completed"},
        ) as mock_visual,
        patch.object(
            worker,
            "fuse_transcript_and_visual",
            return_value={"status": "completed"},
        ) as mock_fusion,
    ):
        result = worker.process_transcription_job(job_id)

    assert result["status"] == "completed"
    assert result["job_id"] == job_id
    assert result["project_id"] == project_id
    assert result["transcript_id"] == transcript_id
    assert result["recovered_existing_transcript"] is True
    assert result["visual_analysis_completed"] is True
    assert result["fusion_completed"] is True

    mock_extract.assert_not_called()
    mock_chunks.assert_not_called()
    mock_asr.assert_not_called()
    mock_visual.assert_called_once()
    mock_fusion.assert_called_once()

    print("AUDIO EXTRACTION SKIPPED: PASSED")
    print("ASR SKIPPED: PASSED")
    print("VISUAL ANALYSIS: PASSED")
    print("TRANSCRIPT-VISUAL FUSION: PASSED")

    with Session(test_engine) as session:
        saved_job = session.get(ProcessingJob, job_id)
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

        print("JOB COMPLETION: PASSED")
        print("TRANSCRIPT PRESERVATION: PASSED")
        print("Saved words:", len(saved_words))

    print("\nTRANSCRIPT RECOVERY TEST: PASSED")
    print("Existing transcript reused successfully.")
    print("No new transcription was required.")
    print("REAL DATABASE: NOT MODIFIED")

finally:
    worker.engine.dispose()
    test_engine.dispose()

    if source_path.exists():
        source_path.unlink()
