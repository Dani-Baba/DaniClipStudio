
import asyncio
from asyncio import QueueEmpty

from sqlmodel import Session, select

from app.database import engine
from app.models.processing_job import ProcessingJob

from app.services.processing_worker_service import (
    process_transcription_job,
    mark_job_failed,
)

from app.services.source_download_service import (
    process_download_job,
)

from app.services.generation_render_service import (
    process_generation_job,
    process_clip_rerender_job,
)


_queue: asyncio.Queue[int | None] | None = None
_worker_task: asyncio.Task | None = None


SUPPORTED_JOB_TYPES = {
    "download",
    "transcription",
    "generation",
    "clip_rerender",
}


def _get_job_details(job_id: int) -> tuple[str, str] | None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job:
            return None

        return job.job_type, job.status


async def _processing_worker_loop() -> None:
    if _queue is None:
        raise RuntimeError("Processing queue is not initialized.")

    print("[QUEUE] Background worker started.")

    while True:
        job_id = await _queue.get()

        if job_id is None:
            _queue.task_done()
            print("[QUEUE] Shutdown signal received.")
            break

        try:
            job_details = _get_job_details(job_id)

            if job_details is None:
                print(f"[QUEUE] Job {job_id} no longer exists. Skipping.")
                continue

            job_type, job_status = job_details

            if job_status != "queued":
                print(
                    f"[QUEUE] Job {job_id} is {job_status}. "
                    "Skipping dispatch."
                )
                continue

            if job_type not in SUPPORTED_JOB_TYPES:
                print(
                    f"[QUEUE] Unsupported job type for "
                    f"job {job_id}: {job_type}. Skipping."
                )
                continue

            print(f"[QUEUE] Processing {job_type} job {job_id}.")

            if job_type == "download":
                download_result = await asyncio.to_thread(
                    process_download_job,
                    job_id,
                )

                if (
                    isinstance(download_result, dict)
                    and download_result.get("status") == "completed"
                ):
                    transcription_job_id = (
                        download_result.get("transcription_job_id")
                    )

                    if isinstance(transcription_job_id, int):
                        try:
                            await enqueue_transcription_job(
                                transcription_job_id
                            )
                        except Exception as enqueue_error:
                            print(
                                f"[QUEUE] Transcription job "
                                f"{transcription_job_id} could not "
                                f"be enqueued: {enqueue_error}"
                            )

            elif job_type == "transcription":
                await asyncio.to_thread(
                    process_transcription_job,
                    job_id,
                )

            elif job_type == "generation":
                await asyncio.to_thread(
                    process_generation_job,
                    job_id,
                )

            elif job_type == "clip_rerender":
                await asyncio.to_thread(
                    process_clip_rerender_job,
                    job_id,
                )

        except asyncio.CancelledError:
            raise

        except Exception as exc:
            error_message = f"{type(exc).__name__}: {exc}"

            print(
                f"[QUEUE] Unexpected worker error "
                f"for job {job_id}: {error_message}"
            )

            try:
                await asyncio.to_thread(
                    mark_job_failed,
                    job_id,
                    error_message,
                )
            except Exception as update_error:
                print(
                    f"[QUEUE] Could not mark job failed: "
                    f"{update_error}"
                )

        finally:
            _queue.task_done()


async def start_processing_queue() -> None:
    global _queue, _worker_task

    if _worker_task is not None and not _worker_task.done():
        return

    _queue = asyncio.Queue()

    with Session(engine) as session:
        statement = (
            select(ProcessingJob)
            .where(
                ProcessingJob.status == "queued",
                ProcessingJob.job_type.in_(
                    list(SUPPORTED_JOB_TYPES)
                ),
            )
            .order_by(ProcessingJob.id.asc())
        )

        pending_jobs = session.exec(statement).all()

        for job in pending_jobs:
            _queue.put_nowait(job.id)

    print(f"[QUEUE] Restored pending jobs: {len(pending_jobs)}")

    _worker_task = asyncio.create_task(
        _processing_worker_loop()
    )


async def enqueue_processing_job(job_id: int) -> None:
    if (
        isinstance(job_id, bool)
        or not isinstance(job_id, int)
        or job_id < 1
    ):
        raise ValueError("job_id must be a positive integer.")

    if _queue is None or _worker_task is None:
        raise RuntimeError(
            "Processing queue has not been started."
        )

    if _worker_task.done():
        raise RuntimeError(
            "Processing queue worker is not running."
        )

    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job:
            raise ValueError(f"Processing job {job_id} not found.")

        if job.job_type not in SUPPORTED_JOB_TYPES:
            raise ValueError(f"Unsupported job type: {job.job_type}")

        if job.status != "queued":
            raise RuntimeError(
                f"Job must be queued. Current status: {job.status}"
            )

        job_type = job.job_type

    if job_id in list(_queue._queue):
        return

    await _queue.put(job_id)

    print(f"[QUEUE] {job_type} job {job_id} added to queue.")


async def enqueue_transcription_job(job_id: int) -> None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job or job.job_type != "transcription":
            raise ValueError(
                "Only transcription jobs can use this function."
            )

    await enqueue_processing_job(job_id)


async def enqueue_download_job(job_id: int) -> None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job or job.job_type != "download":
            raise ValueError(
                "Only download jobs can use this function."
            )

    await enqueue_processing_job(job_id)


async def enqueue_generation_job(job_id: int) -> None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job or job.job_type != "generation":
            raise ValueError(
                "Only generation jobs can use this function."
            )

    await enqueue_processing_job(job_id)


async def enqueue_clip_rerender_job(job_id: int) -> None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job or job.job_type != "clip_rerender":
            raise ValueError(
                "Only clip re-render jobs can use this function."
            )

    await enqueue_processing_job(job_id)


async def stop_processing_queue() -> None:
    global _queue, _worker_task

    if _queue is None or _worker_task is None:
        return

    if not _worker_task.done():
        while True:
            try:
                _queue.get_nowait()
                _queue.task_done()
            except QueueEmpty:
                break

        _queue.put_nowait(None)

        await _worker_task

    _worker_task = None
    _queue = None

    print("[QUEUE] Shutdown completed safely.")
