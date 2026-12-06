
import shutil
import subprocess
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yt_dlp

from sqlalchemy import update
from sqlmodel import Session

from app.database import engine
from app.models.project import Project
from app.models.processing_job import ProcessingJob

from app.services.source_metadata_service import identify_source

from app.services.storage_service import (
    ensure_project_storage,
    get_source_directory,
)


MAX_DOWNLOAD_SIZE = 5 * 1024 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".webm",
    ".m4v",
    ".avi",
}

QUALITY_LIMITS = {
    "480p": 480,
    "720p": 720,
    "1080p": 1080,
}


class DownloadCancelledError(Exception):
    """Raised when a download cancellation is requested."""


def _get_format_selector(download_quality: str) -> str:
    """
    Build a strict yt-dlp format selector.
    Never fall back to a resolution above the selected limit.
    """

    if download_quality not in QUALITY_LIMITS:
        raise ValueError(
            f"Unsupported download quality: {download_quality}"
        )

    max_height = QUALITY_LIMITS[download_quality]

    return (
        f"bestvideo[height<={max_height}]+bestaudio/"
        f"best[height<={max_height}]"
    )


def _check_download_cancelled(job_id: int) -> None:
    """Check whether the user requested download cancellation."""

    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job:
            raise RuntimeError(
                f"Download job {job_id} no longer exists."
            )

        if job.status in ("cancelling", "cancelled"):
            raise DownloadCancelledError(
                f"Download job {job_id} was cancelled."
            )

        if job.status != "processing":
            raise RuntimeError(
                f"Download job {job_id} is no longer processing. "
                f"Current status: {job.status}"
            )


def _mark_download_cancelled(job_id: int) -> None:
    """Finalize cancellation after temporary-file cleanup."""

    with Session(engine) as session:
        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.job_type == "download",
                ProcessingJob.status.in_(
                    ["cancelling", "cancelled"]
                ),
            )
            .values(
                status="cancelled",
                completed_at=datetime.now(timezone.utc),
                error_message=None,
            )
        )

        session.exec(statement)
        session.commit()


def _mark_download_failed(
    job_id: int,
    error_message: str,
) -> None:
    """Mark a genuine download failure without overwriting cancellation."""

    with Session(engine) as session:
        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.job_type == "download",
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


def _update_download_progress(
    job_id: int,
    progress: int,
) -> None:
    progress = max(1, min(99, progress))

    statement = (
        update(ProcessingJob)
        .where(
            ProcessingJob.id == job_id,
            ProcessingJob.status == "processing",
            ProcessingJob.job_type == "download",
        )
        .values(progress=progress)
    )

    with Session(engine) as session:
        result = session.exec(statement)
        session.commit()

        if result.rowcount != 1:
            _check_download_cancelled(job_id)

            raise RuntimeError(
                f"Could not update download progress for job {job_id}."
            )


def _claim_download_job(job_id: int) -> int | None:
    """Atomically claim a queued download job."""

    with Session(engine) as session:
        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.status == "queued",
                ProcessingJob.job_type == "download",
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
                f"Download job {job_id} disappeared after claiming."
            )

        return job.project_id


def _validate_selected_resolution(
    info: dict,
    max_height: int,
) -> None:
    """Verify yt-dlp selected no video format above the cap."""

    selected_formats = info.get("requested_formats") or []

    for selected_format in selected_formats:
        if not isinstance(selected_format, dict):
            continue

        if selected_format.get("vcodec") == "none":
            continue

        height = selected_format.get("height")

        if height is not None and height > max_height:
            raise RuntimeError(
                f"Selected video format exceeds the "
                f"{max_height}p download limit."
            )

    selected_height = info.get("height")

    if selected_height is not None and selected_height > max_height:
        raise RuntimeError(
            f"Downloaded video exceeds the "
            f"{max_height}p download limit."
        )


def _validate_final_video_resolution(
    video_path: Path,
    max_height: int,
) -> int:
    """
    Inspect the actual downloaded video using ffprobe.
    Reject the file if its video stream exceeds the selected cap.
    """

    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=height",
        "-of",
        "csv=s=x:p=0",
        str(video_path),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )

    except FileNotFoundError as exc:
        raise RuntimeError(
            "ffprobe was not found. Please verify FFmpeg installation."
        ) from exc

    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "Video resolution verification timed out."
        ) from exc

    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Could not verify downloaded video resolution: "
            f"{exc.stderr[-1000:]}"
        ) from exc

    height_text = result.stdout.strip()

    if not height_text:
        raise RuntimeError(
            "Downloaded file does not contain a readable video stream."
        )

    try:
        actual_height = int(height_text.splitlines()[0].strip())

    except ValueError as exc:
        raise RuntimeError(
            f"Invalid video resolution reported by ffprobe: {height_text}"
        ) from exc

    if actual_height > max_height:
        raise RuntimeError(
            f"Actual video resolution is {actual_height}p, "
            f"which exceeds the selected {max_height}p limit."
        )

    print(
        f"[DOWNLOAD] Actual video resolution verified: "
        f"{actual_height}p (maximum {max_height}p)."
    )

    return actual_height


def _find_downloaded_path(
    info: dict,
    completed_file: dict[str, str],
) -> Path | None:
    """Find the final filepath reported by yt-dlp."""

    candidates: list[str] = []

    if completed_file.get("path"):
        candidates.append(completed_file["path"])

    if info.get("filepath"):
        candidates.append(info["filepath"])

    if info.get("_filename"):
        candidates.append(info["_filename"])

    for item in info.get("requested_downloads") or []:
        if isinstance(item, dict) and item.get("filepath"):
            candidates.append(item["filepath"])

    for candidate in candidates:
        try:
            path = Path(candidate).resolve()

            if path.is_file():
                return path

        except (OSError, TypeError, ValueError):
            continue

    return None


def _cleanup_download_files(
    temporary_directory: Path | None,
    download_prefix: str | None,
    final_file: Path | None = None,
) -> None:
    """Remove only files belonging to this download job."""

    if final_file and final_file.exists():
        try:
            final_file.unlink()

        except OSError as exc:
            print(
                f"[DOWNLOAD] Could not remove final file "
                f"{final_file}: {exc}"
            )

    if temporary_directory and download_prefix:
        for temporary_file in temporary_directory.glob(
            f"{download_prefix}*"
        ):
            try:
                if temporary_file.is_file():
                    temporary_file.unlink()

                elif temporary_file.is_dir():
                    shutil.rmtree(temporary_file)

            except OSError as exc:
                print(
                    f"[DOWNLOAD] Could not clean temporary file "
                    f"{temporary_file}: {exc}"
                )


def process_download_job(job_id: int) -> dict[str, Any]:
    """Download one supported source video into its project directory."""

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

        if job.job_type != "download":
            raise ValueError(
                f"Unsupported job type: {job.job_type}"
            )

        if job.status != "queued":
            if job.status in ("cancelling", "cancelled"):
                return {
                    "job_id": job_id,
                    "status": "cancelled",
                }

            raise RuntimeError(
                f"Job must be queued. Current status: {job.status}"
            )

        project = session.get(Project, job.project_id)

        if not project:
            raise ValueError(
                f"Project {job.project_id} not found."
            )

        source_url = project.source_url
        project_id = project.id
        download_quality = job.download_quality or "1080p"

    format_selector = _get_format_selector(download_quality)
    max_height = QUALITY_LIMITS[download_quality]

    claimed_project_id = _claim_download_job(job_id)

    if claimed_project_id is None:
        with Session(engine) as session:
            current_job = session.get(ProcessingJob, job_id)

            if current_job and current_job.status in (
                "cancelling",
                "cancelled",
            ):
                _mark_download_cancelled(job_id)

                return {
                    "job_id": job_id,
                    "project_id": project_id,
                    "status": "cancelled",
                }

        raise RuntimeError(
            f"Download job {job_id} could not be claimed."
        )

    if not source_url:
        error_message = "Project has no source URL."

        _mark_download_failed(job_id, error_message)

        return {
            "job_id": job_id,
            "project_id": project_id,
            "status": "failed",
            "error_message": error_message,
        }

    temporary_directory: Path | None = None
    final_file: Path | None = None
    download_prefix: str | None = None

    try:
        _check_download_cancelled(job_id)

        source_type = identify_source(source_url)

        directories = ensure_project_storage(project_id)

        source_directory = get_source_directory(project_id)
        temporary_directory = directories["temporary"]

        download_id = uuid.uuid4().hex
        download_prefix = f".download_{download_id}"

        output_template = str(
            temporary_directory / f"{download_prefix}.%(ext)s"
        )

        completed_file: dict[str, str] = {}
        last_progress = 0

        def progress_hook(data: dict) -> None:
            nonlocal last_progress

            _check_download_cancelled(job_id)

            status = data.get("status")

            if status not in ("downloading", "finished"):
                return

            downloaded = data.get("downloaded_bytes") or 0

            if downloaded > MAX_DOWNLOAD_SIZE:
                raise yt_dlp.utils.DownloadError(
                    "Video exceeds the maximum download size of 5 GB."
                )

            total = (
                data.get("total_bytes")
                or data.get("total_bytes_estimate")
            )

            if total and total > MAX_DOWNLOAD_SIZE:
                raise yt_dlp.utils.DownloadError(
                    "Video exceeds the maximum download size of 5 GB."
                )

            if status == "downloading" and total:
                percentage = min(
                    95,
                    max(1, int(downloaded * 100 / total)),
                )

                if percentage != last_progress:
                    _update_download_progress(
                        job_id,
                        percentage,
                    )

                    last_progress = percentage

        def after_move_hook(data: dict) -> None:
            _check_download_cancelled(job_id)

            info_dict = data.get("info_dict") or {}
            filepath = info_dict.get("filepath")

            if filepath:
                completed_file["path"] = str(filepath)

        options = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,

            # Strict resolution cap: no 2K or 4K fallback.
            "format": format_selector,

            "merge_output_format": "mp4",
            "outtmpl": output_template,
            "max_filesize": MAX_DOWNLOAD_SIZE,
            "socket_timeout": 30,
            "retries": 2,
            "fragment_retries": 2,
            "continuedl": False,
            "overwrites": False,
            "restrictfilenames": True,
            "windowsfilenames": True,
            "progress_hooks": [progress_hook],
            "postprocessor_hooks": [after_move_hook],
            "js_runtimes": {
                "node": {},
            },
            "remote_components": [
                "ejs:github",
            ],
        }

        print(
            f"[DOWNLOAD] Starting job {job_id}, "
            f"project {project_id}, source {source_type}, "
            f"quality {download_quality}, maximum {max_height}p."
        )

        with yt_dlp.YoutubeDL(options) as downloader:
            info = downloader.extract_info(
                source_url,
                download=True,
            )

        _check_download_cancelled(job_id)

        if not info:
            raise RuntimeError(
                "The source did not return download information."
            )

        if info.get("_type") in ("playlist", "multi_video"):
            raise RuntimeError(
                "Playlist and multi-video downloads are not supported."
            )

        _validate_selected_resolution(
            info,
            max_height,
        )

        downloaded_path = _find_downloaded_path(
            info,
            completed_file,
        )

        if downloaded_path is None:
            raise RuntimeError(
                "Downloader did not report a valid final video file."
            )

        resolved_temp = temporary_directory.resolve()

        if downloaded_path.parent != resolved_temp:
            raise RuntimeError(
                "Downloaded file is outside the expected temporary directory."
            )

        file_size = downloaded_path.stat().st_size

        if file_size <= 0:
            raise RuntimeError(
                "Downloaded video file is empty."
            )

        if file_size > MAX_DOWNLOAD_SIZE:
            raise RuntimeError(
                "Downloaded video exceeds the maximum size of 5 GB."
            )

        extension = downloaded_path.suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise RuntimeError(
                f"Unsupported downloaded video format: "
                f"{extension or 'unknown'}"
            )

        _validate_final_video_resolution(
            downloaded_path,
            max_height,
        )

        _check_download_cancelled(job_id)

        final_file = (
            source_directory
            / f"source_{uuid.uuid4().hex}{extension}"
        )

        downloaded_path.replace(final_file)

        if not final_file.is_file() or final_file.stat().st_size <= 0:
            raise RuntimeError(
                "Final video file verification failed."
            )

        _check_download_cancelled(job_id)

        # Finalize project source and job completion atomically.
        # Cancellation and completion cannot both win this transaction.
        with Session(engine) as session:
            job = session.get(ProcessingJob, job_id)
            project = session.get(Project, project_id)

            if not job:
                raise RuntimeError(
                    f"Download job {job_id} disappeared."
                )

            if not project:
                raise RuntimeError(
                    f"Project {project_id} disappeared."
                )

            if job.status != "processing":
                if job.status in ("cancelling", "cancelled"):
                    cancelled = True

                else:
                    raise RuntimeError(
                        f"Download job cannot be completed. "
                        f"Current status: {job.status}"
                    )

            else:
                cancelled = False

                project.source_path = str(
                    final_file.resolve()
                )

                job.status = "completed"
                job.progress = 100
                job.completed_at = datetime.now(timezone.utc)
                job.error_message = None

                session.add(project)
                session.add(job)

                session.commit()

        if cancelled:
            _cleanup_download_files(
                temporary_directory,
                download_prefix,
                final_file,
            )

            _mark_download_cancelled(job_id)

            print(
                f"[DOWNLOAD] Job {job_id} cancelled before completion."
            )

            return {
                "job_id": job_id,
                "project_id": project_id,
                "status": "cancelled",
            }

        print(
            f"[DOWNLOAD] Job {job_id} completed. Saved: {final_file}"
        )

        return {
            "job_id": job_id,
            "project_id": project_id,
            "status": "completed",
            "progress": 100,
            "download_quality": download_quality,
            "maximum_height": max_height,
            "source_path": str(final_file.resolve()),
            "size_bytes": final_file.stat().st_size,
        }

    except DownloadCancelledError as exc:
        print(
            f"[DOWNLOAD] Job {job_id} cancellation requested: {exc}"
        )

        _cleanup_download_files(
            temporary_directory,
            download_prefix,
            final_file,
        )

        _mark_download_cancelled(job_id)

        return {
            "job_id": job_id,
            "project_id": project_id,
            "status": "cancelled",
        }

    except Exception as exc:
        error_message = f"{type(exc).__name__}: {exc}"

        print(
            f"[DOWNLOAD] Job {job_id} failed: {error_message}"
        )

        _cleanup_download_files(
            temporary_directory,
            download_prefix,
            final_file,
        )

        try:
            _mark_download_failed(
                job_id,
                error_message,
            )

        except Exception as update_error:
            print(
                f"[DOWNLOAD] Could not update failed job: "
                f"{update_error}"
            )

        with Session(engine) as session:
            current_job = session.get(ProcessingJob, job_id)

            if current_job and current_job.status in (
                "cancelling",
                "cancelled",
            ):
                _mark_download_cancelled(job_id)

                return {
                    "job_id": job_id,
                    "project_id": project_id,
                    "status": "cancelled",
                }

        return {
            "job_id": job_id,
            "project_id": project_id,
            "status": "failed",
            "error_message": error_message,
        }

    finally:
        _cleanup_download_files(
            temporary_directory,
            download_prefix,
        )
