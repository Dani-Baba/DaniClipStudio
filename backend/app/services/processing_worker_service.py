
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import update
from sqlmodel import Session, select

from app.database import engine
from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.models.original_transcript import OriginalTranscript

from app.services.storage_service import ensure_project_storage
from app.services.audio_extraction_service import extract_project_audio
from app.services.audio_chunking_service import prepare_project_audio_chunks
from app.services.asr_inference_service import transcribe_project_audio_chunks
from app.services.transcript_service import save_original_transcript


def update_job_progress(job_id: int, progress: int) -> None:

    progress = max(0, min(100, progress))

    with Session(engine) as session:

        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.status == "processing",
            )
            .values(progress=progress)
        )

        result = session.exec(statement)
        session.commit()

        if result.rowcount != 1:
            raise RuntimeError(
                f"Could not update progress for job {job_id}."
            )


def mark_job_failed(
    job_id: int,
    error_message: str,
) -> None:
    """
    Mark a job as failed only while it is genuinely processing.

    Never overwrite completed, failed, cancelling or cancelled states.
    """

    with Session(engine) as session:

        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.status == "processing",
            )
            .values(
                status="failed",
                error_message=error_message[:4000],
                completed_at=datetime.now(timezone.utc),
            )
        )

        session.exec(statement)
        session.commit()


def _claim_transcription_job(
    job_id: int,
) -> tuple[int, int] | None:
    """
    Atomically claim a queued transcription job.
    """

    with Session(engine) as session:

        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.status == "queued",
                ProcessingJob.job_type == "transcription",
            )
            .values(
                status="processing",
                progress=1,
                started_at=datetime.now(timezone.utc),
                completed_at=None,
                interrupted_at=None,
                error_message=None,
            )
        )

        result = session.exec(statement)
        session.commit()

        if result.rowcount != 1:
            return None

        job = session.get(
            ProcessingJob,
            job_id,
        )

        if not job:
            raise ValueError(
                f"Job {job_id} not found after claiming."
            )

        return job.project_id, job.id


def _reconcile_existing_transcript(
    job_id: int,
) -> dict[str, Any] | None:
    """
    Recover a transcript saved by an earlier attempt.
    """

    with Session(engine) as session:

        transcript = session.exec(
            select(OriginalTranscript).where(
                OriginalTranscript.job_id == job_id
            )
        ).first()

        if not transcript:
            return None

        job = session.get(
            ProcessingJob,
            job_id,
        )

        if not job:
            raise ValueError(
                f"Job {job_id} not found."
            )

        if job.status != "processing":
            raise RuntimeError(
                f"Cannot reconcile job in state {job.status}."
            )

        job.status = "completed"
        job.progress = 100
        job.completed_at = datetime.now(timezone.utc)
        job.error_message = None

        session.add(job)
        session.commit()

        print(
            f"[WORKER] Existing transcript recovered. "
            f"Job: {job_id}, Transcript: {transcript.id}"
        )

        return {
            "job_id": job_id,
            "project_id": job.project_id,
            "status": "completed",
            "progress": 100,
            "transcript_id": transcript.id,
            "audio_duration": transcript.audio_duration,
            "full_text": transcript.full_text,
            "recovered_existing_transcript": True,
        }


def process_transcription_job(
    job_id: int,
) -> dict[str, Any]:

    if (
        isinstance(job_id, bool)
        or not isinstance(job_id, int)
        or job_id < 1
    ):
        raise ValueError(
            "job_id must be a positive integer."
        )

    with Session(engine) as session:

        job = session.get(
            ProcessingJob,
            job_id,
        )

        if not job:
            raise ValueError(
                f"Processing job {job_id} not found."
            )

        if job.job_type != "transcription":
            raise ValueError(
                f"Unsupported job type: {job.job_type}"
            )

        if job.status != "queued":
            raise RuntimeError(
                f"Job must be queued. Current status: {job.status}"
            )

    claimed = _claim_transcription_job(job_id)

    if claimed is None:
        raise RuntimeError(
            f"Job {job_id} could not be claimed."
        )

    project_id, _ = claimed

    try:

        print(
            f"[WORKER] Starting transcription job {job_id}."
        )

        print(
            f"[WORKER] Project ID: {project_id}"
        )

        # Recover if a transcript was saved previously.
        recovered = _reconcile_existing_transcript(job_id)

        if recovered is not None:
            return recovered

        # Load project source.
        with Session(engine) as session:

            project = session.get(
                Project,
                project_id,
            )

            if not project:
                raise ValueError(
                    f"Project {project_id} not found."
                )

            source_path_value = project.source_path

        if not source_path_value:
            raise ValueError(
                "Project has no local video source. "
                "URL downloading is not implemented yet."
            )

        source_path = Path(
            source_path_value
        ).expanduser()

        if not source_path.is_file():
            raise FileNotFoundError(
                f"Source video not found: {source_path}"
            )

        print(
            f"[WORKER] Source: {source_path}"
        )

        ensure_project_storage(project_id)

        # Step 1: Extract audio.
        print("[WORKER] Extracting audio...")

        extraction_report = extract_project_audio(
            project_id=project_id,
            source_path=source_path,
        )

        audio_path = extraction_report["audio_path"]

        update_job_progress(job_id, 20)

        # Step 2: Prepare chunks.
        print("[WORKER] Preparing audio chunks...")

        chunk_report = prepare_project_audio_chunks(
            project_id=project_id,
            audio_path=audio_path,
        )

        update_job_progress(job_id, 35)

        # Step 3: Run Parakeet ASR.
        print("[WORKER] Running Parakeet transcription...")

        update_job_progress(job_id, 40)

        with Session(engine) as session:

            asr_report = transcribe_project_audio_chunks(
                session=session,
                project_id=project_id,
            )

        update_job_progress(job_id, 85)

        # Step 4: Save transcript and job completion
        # in one transaction.
        print("[WORKER] Saving original transcript...")

        with Session(engine) as session:

            existing_transcript = session.exec(
                select(OriginalTranscript).where(
                    OriginalTranscript.job_id == job_id
                )
            ).first()

            if existing_transcript:

                job = session.get(
                    ProcessingJob,
                    job_id,
                )

                if not job:
                    raise RuntimeError(
                        "Processing job disappeared."
                    )

                job.status = "completed"
                job.progress = 100
                job.completed_at = datetime.now(timezone.utc)
                job.error_message = None

                session.add(job)
                session.commit()

                transcript_id = existing_transcript.id

            else:

                transcript = save_original_transcript(
                    session,
                    project_id=project_id,
                    job_id=job_id,
                    words=asr_report["words"],
                    audio_duration=asr_report["audio_duration"],
                    full_text=asr_report["full_text"],
                    language=asr_report["language"],
                    engine=asr_report["engine"],
                    model_name=asr_report["model_name"],
                    model_version=asr_report["model_version"],
                    commit=False,
                )

                transcript_id = transcript.id

                job = session.get(
                    ProcessingJob,
                    job_id,
                )

                if not job:
                    raise RuntimeError(
                        "Processing job disappeared before completion."
                    )

                job.status = "completed"
                job.progress = 100
                job.completed_at = datetime.now(timezone.utc)
                job.error_message = None

                session.add(job)

                # Single atomic commit for transcript,
                # transcript words and job completion.
                session.commit()

                session.refresh(transcript)

        print(
            f"[WORKER] Job {job_id} completed. "
            f"Transcript ID: {transcript_id}"
        )

        return {
            "job_id": job_id,
            "project_id": project_id,
            "status": "completed",
            "progress": 100,
            "transcript_id": transcript_id,
            "audio_duration": asr_report["audio_duration"],
            "total_chunks": chunk_report["total_chunks"],
            "total_words": asr_report["final_word_count"],
            "full_text": asr_report["full_text"],
        }

    except Exception as exc:

        error_message = (
            f"{type(exc).__name__}: {exc}"
        )

        print(
            f"[WORKER] Job {job_id} failed: {error_message}"
        )

        try:
            mark_job_failed(
                job_id,
                error_message,
            )

        except Exception as update_error:

            print(
                f"[WORKER] Could not update failed job: "
                f"{update_error}"
            )

        with Session(engine) as session:
            current_job = session.get(
                ProcessingJob,
                job_id,
            )

            current_status = (
                current_job.status
                if current_job
                else "missing"
            )

        return {
            "job_id": job_id,
            "project_id": project_id,
            "status": current_status,
            "error_message": error_message,
        }
