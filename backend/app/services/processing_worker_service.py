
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
from app.services.visual_analysis_service import analyze_video
from app.services.transcript_visual_fusion_service import (
    fuse_transcript_and_visual,
)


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

        job = session.get(ProcessingJob, job_id)

        if not job:
            raise ValueError(
                f"Job {job_id} not found after claiming."
            )

        return job.project_id, job.id


def _get_existing_transcript(
    job_id: int,
) -> dict[str, Any] | None:
    """
    Retrieve a transcript saved by an earlier attempt.
    Does not complete the processing job.
    """

    with Session(engine) as session:
        transcript = session.exec(
            select(OriginalTranscript).where(
                OriginalTranscript.job_id == job_id
            )
        ).first()

        if not transcript:
            return None

        return {
            "transcript_id": transcript.id,
            "audio_duration": transcript.audio_duration,
            "full_text": transcript.full_text,
            "recovered_existing_transcript": True,
        }


def _complete_transcription_job(
    job_id: int,
) -> None:
    """
    Complete the job only after transcription and analysis succeed.
    """

    with Session(engine) as session:
        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.status == "processing",
            )
            .values(
                status="completed",
                progress=100,
                completed_at=datetime.now(timezone.utc),
                error_message=None,
            )
        )

        result = session.exec(statement)
        session.commit()

        if result.rowcount != 1:
            raise RuntimeError(
                f"Could not complete processing job {job_id}."
            )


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
        job = session.get(ProcessingJob, job_id)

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
            f"[WORKER] Starting transcription pipeline. "
            f"Job: {job_id}, Project: {project_id}"
        )

        # Load project source.
        with Session(engine) as session:
            project = session.get(Project, project_id)

            if not project:
                raise ValueError(
                    f"Project {project_id} not found."
                )

            source_path_value = project.source_path

        if not source_path_value:
            raise ValueError(
                "Project has no local video source."
            )

        source_path = Path(
            source_path_value
        ).expanduser()

        if not source_path.is_file():
            raise FileNotFoundError(
                f"Source video not found: {source_path}"
            )

        print(f"[WORKER] Source: {source_path}")

        ensure_project_storage(project_id)

        # Step 1: Reuse an existing transcript when retrying.
        transcript_data = _get_existing_transcript(job_id)

        if transcript_data is not None:
            print(
                "[WORKER] Existing transcript found. "
                "Skipping audio extraction and ASR."
            )

        else:
            # Step 2: Extract audio.
            print("[WORKER] Extracting audio...")

            extraction_report = extract_project_audio(
                project_id=project_id,
                source_path=source_path,
            )

            audio_path = extraction_report["audio_path"]

            update_job_progress(job_id, 20)

            # Step 3: Prepare audio chunks.
            print("[WORKER] Preparing audio chunks...")

            chunk_report = prepare_project_audio_chunks(
                project_id=project_id,
                audio_path=audio_path,
            )

            update_job_progress(job_id, 35)

            # Step 4: Run Parakeet ASR.
            print("[WORKER] Running Parakeet transcription...")

            update_job_progress(job_id, 40)

            def report_asr_progress(
                completed_chunks: int,
                total_chunks: int,
            ) -> None:
                if total_chunks < 1:
                    return

                completed_chunks = max(
                    0,
                    min(total_chunks, completed_chunks),
                )

                progress = 40 + round(
                    45 * completed_chunks / total_chunks
                )

                update_job_progress(job_id, progress)

                print(
                    f"[WORKER] ASR progress: "
                    f"{completed_chunks}/{total_chunks} chunks "
                    f"({progress}%)."
                )

            with Session(engine) as session:
                asr_report = transcribe_project_audio_chunks(
                    session=session,
                    project_id=project_id,
                    progress_callback=report_asr_progress,
                )

            update_job_progress(job_id, 85)

            # Step 5: Save original transcript.
            print("[WORKER] Saving original transcript...")

            with Session(engine) as session:
                existing_transcript = session.exec(
                    select(OriginalTranscript).where(
                        OriginalTranscript.job_id == job_id
                    )
                ).first()

                if existing_transcript:
                    transcript_data = {
                        "transcript_id": existing_transcript.id,
                        "audio_duration": existing_transcript.audio_duration,
                        "full_text": existing_transcript.full_text,
                        "recovered_existing_transcript": True,
                    }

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

                    transcript_data = {
                        "transcript_id": transcript.id,
                        "audio_duration": asr_report["audio_duration"],
                        "full_text": asr_report["full_text"],
                        "recovered_existing_transcript": False,
                    }

                # Commit transcript independently.
                # If later analysis fails, this transcript remains safe.
                session.commit()

        transcript_id = transcript_data["transcript_id"]

        print(
            f"[WORKER] Transcript ready. ID: {transcript_id}"
        )

        # Step 6: Visual analysis.
        update_job_progress(job_id, 88)

        print("[WORKER] Starting visual analysis...")

        visual_report = analyze_video(
            project_id=project_id,
            source_video_path=source_path,
        )

        print(
            "[WORKER] Visual analysis completed. "
            f"Project: {project_id}"
        )

        # Step 7: Transcript-visual fusion.
        update_job_progress(job_id, 94)

        print(
            "[WORKER] Starting transcript-visual fusion..."
        )

        fusion_report = fuse_transcript_and_visual(
            project_id=project_id,
        )

        print(
            "[WORKER] Transcript-visual fusion completed. "
            f"Project: {project_id}"
        )

        # Step 8: Complete only after all pipeline stages succeed.
        _complete_transcription_job(job_id)

        print(
            f"[WORKER] Pipeline completed successfully. "
            f"Job: {job_id}, Transcript: {transcript_id}"
        )

        result = {
            "job_id": job_id,
            "project_id": project_id,
            "status": "completed",
            "progress": 100,
            "transcript_id": transcript_id,
            "audio_duration": transcript_data["audio_duration"],
            "full_text": transcript_data["full_text"],
            "recovered_existing_transcript": transcript_data[
                "recovered_existing_transcript"
            ],
            "visual_analysis_completed": True,
            "fusion_completed": True,
        }

        if "chunk_report" in locals():
            result["total_chunks"] = chunk_report["total_chunks"]

        if "asr_report" in locals():
            result["total_words"] = asr_report["final_word_count"]

        return result

    except Exception as exc:
        error_message = (
            f"{type(exc).__name__}: {exc}"
        )

        print(
            f"[WORKER] Pipeline failed. "
            f"Job: {job_id}, Error: {error_message}"
        )

        try:
            mark_job_failed(
                job_id,
                error_message,
            )

        except Exception as update_error:
            print(
                "[WORKER] Could not update failed job: "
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
