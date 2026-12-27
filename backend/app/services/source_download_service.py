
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
from app.services.project_thumbnail_service import generate_project_thumbnail
from app.services.runtime_manager import resolve_executable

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


class DownloadCleanupError(RuntimeError):
    """Raised when download-specific files cannot be fully removed."""


def _get_format_selector(download_quality: str) -> str:
    """Build a strict yt-dlp format selector."""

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
    """Finalize cancellation after verified file cleanup."""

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


def _mark_download_cleanup_failed(
    job_id: int,
    error_message: str,
) -> None:
    """
    Record an incomplete cleanup as a failure.

    A job is never marked cancelled when its own temporary or final
    download file could not be removed.
    """

    with Session(engine) as session:
        statement = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.job_type == "download",
                ProcessingJob.status.in_(
                    ["processing", "cancelling"]
                ),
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
    """Inspect the actual downloaded video using ffprobe."""

    ffprobe_path = resolve_executable("ffprobe")

    if not ffprobe_path:
        raise RuntimeError(
            "FFprobe was not found in DaniClip Runtime or system PATH."
        )

    command = [
        ffprobe_path,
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
    allowed_final_directory: Path | None = None,
) -> None:
    """
    Remove only files belonging to this download job.

    Temporary files must be direct children of the supplied temporary
    directory and must match this job's generated prefix.

    A final file can only be removed from the explicitly supplied
    project source directory and must have the generated source_ prefix.

    Raises DownloadCleanupError if any target remains or cannot be removed.
    """

    errors: list[str] = []

    if final_file is not None:
        try:
            if allowed_final_directory is None:
                raise DownloadCleanupError(
                    "Cannot verify final-file directory; refusing deletion."
                )

            expected_source_directory = (
                allowed_final_directory.resolve()
            )

            final_path = Path(final_file)

            # Do not follow a final-file symlink to another location.
            if final_path.is_symlink():
                final_parent = final_path.parent.resolve()
            else:
                final_parent = final_path.parent.resolve()

            if final_parent != expected_source_directory:
                raise DownloadCleanupError(
                    "Final file is outside the expected project source directory."
                )

            if not final_path.name.startswith("source_"):
                raise DownloadCleanupError(
                    "Final filename does not match the generated source-file pattern."
                )

            if final_path.is_symlink() or final_path.is_file():
                final_path.unlink()

            elif final_path.exists():
                raise DownloadCleanupError(
                    "Generated final-file target is not a regular file."
                )

            if final_path.exists() or final_path.is_symlink():
                raise DownloadCleanupError(
                    f"Final file still exists after cleanup: {final_path}"
                )

        except Exception as exc:
            errors.append(
                f"Final-file cleanup failed: {exc}"
            )

    if temporary_directory is not None and download_prefix is not None:
        try:
            if (
                not download_prefix.startswith(".download_")
                or Path(download_prefix).name != download_prefix
                or "/" in download_prefix
                or "\\" in download_prefix
            ):
                raise DownloadCleanupError(
                    "Unsafe temporary download prefix; refusing cleanup."
                )

            temp_root = temporary_directory.resolve()

            if not temp_root.is_dir():
                raise DownloadCleanupError(
                    f"Temporary directory is missing: {temp_root}"
                )

            matching_files = list(
                temp_root.glob(f"{download_prefix}*")
            )

            for temporary_file in matching_files:
                try:
                    # glob() returns direct children, but verify again.
                    if temporary_file.parent.resolve() != temp_root:
                        raise DownloadCleanupError(
                            "Temporary cleanup target is outside its expected directory."
                        )

                    if temporary_file.is_symlink():
                        temporary_file.unlink()

                    elif temporary_file.is_file():
                        temporary_file.unlink()

                    elif temporary_file.is_dir():
                        shutil.rmtree(temporary_file)

                    else:
                        raise DownloadCleanupError(
                            f"Unsupported temporary cleanup target: {temporary_file}"
                        )

                    if (
                        temporary_file.exists()
                        or temporary_file.is_symlink()
                    ):
                        raise DownloadCleanupError(
                            f"Temporary file remains after cleanup: {temporary_file}"
                        )

                except Exception as exc:
                    errors.append(
                        f"Temporary cleanup failed for "
                        f"{temporary_file}: {exc}"
                    )

            # Verify that no matching job-specific files remain.
            remaining = list(
                temp_root.glob(f"{download_prefix}*")
            )

            if remaining:
                errors.append(
                    "Job-specific temporary files remain: "
                    + ", ".join(str(item) for item in remaining)
                )

        except Exception as exc:
            errors.append(
                f"Temporary-directory cleanup failed: {exc}"
            )

    if errors:
        raise DownloadCleanupError(
            " | ".join(errors)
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
    source_directory: Path | None = None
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

        ffmpeg_path = resolve_executable("ffmpeg")
        node_path = resolve_executable("node")

        if not ffmpeg_path:
            raise RuntimeError(
                "FFmpeg was not found in DaniClip Runtime or system PATH."
            )

        js_runtime_config = (
            {"node": {"path": node_path}}
            if node_path
            else {"node": {}}
        )

        options = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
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
            "js_runtimes": js_runtime_config,
            "ffmpeg_location": ffmpeg_path,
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

        # Remove and verify this job's temporary files before completion.
        _cleanup_download_files(
            temporary_directory,
            download_prefix,
        )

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

                # Create transcription in the same transaction
                # as successful download completion.
                transcription_job = ProcessingJob(
                    project_id=project_id,
                    job_type="transcription",
                    status="queued",
                    progress=0,
                )

                session.add(project)
                session.add(job)
                session.add(transcription_job)

                session.commit()
                session.refresh(transcription_job)

        if cancelled:
            _cleanup_download_files(
                temporary_directory,
                download_prefix,
                final_file,
                source_directory,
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

        # Generate and persist the project thumbnail.
        # This is deliberately separate from download completion:
        # thumbnail failure must never fail a successful download.
        try:
            generated_thumbnail = generate_project_thumbnail(
                project_id,
                final_file,
            )

            if generated_thumbnail:
                with Session(engine) as session:
                    project = session.get(Project, project_id)

                    if project:
                        project.thumbnail_path = str(
                            generated_thumbnail.resolve()
                        )
                        session.add(project)
                        session.commit()

                        print(
                            f"[THUMBNAIL] Project {project_id} "
                            f"thumbnail saved: {generated_thumbnail}"
                        )
            else:
                print(
                    f"[THUMBNAIL] Could not generate thumbnail "
                    f"for project {project_id}. Download remains successful."
                )

        except Exception as thumbnail_error:
            print(
                f"[THUMBNAIL] Thumbnail generation failed for "
                f"project {project_id}: {thumbnail_error}"
            )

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
            "transcription_job_id": transcription_job.id,
        }

    except DownloadCancelledError as exc:
        print(
            f"[DOWNLOAD] Job {job_id} cancellation requested: {exc}"
        )

        try:
            _cleanup_download_files(
                temporary_directory,
                download_prefix,
                final_file,
                source_directory,
            )

        except DownloadCleanupError as cleanup_error:
            error_message = (
                "Cancellation requested, but download cleanup was incomplete: "
                f"{cleanup_error}"
            )

            print(
                f"[DOWNLOAD] {error_message}"
            )

            _mark_download_cleanup_failed(
                job_id,
                error_message,
            )

            return {
                "job_id": job_id,
                "project_id": project_id,
                "status": "failed",
                "error_message": error_message,
            }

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

        cleanup_error_message: str | None = None

        try:
            _cleanup_download_files(
                temporary_directory,
                download_prefix,
                final_file,
                source_directory,
            )

        except DownloadCleanupError as cleanup_error:
            cleanup_error_message = str(cleanup_error)

            error_message = (
                f"{error_message} | Cleanup also failed: "
                f"{cleanup_error_message}"
            )

            print(
                f"[DOWNLOAD] Cleanup error: {cleanup_error_message}"
            )

        try:
            if cleanup_error_message:
                _mark_download_cleanup_failed(
                    job_id,
                    error_message,
                )

            else:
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
                if cleanup_error_message:
                    _mark_download_cleanup_failed(
                        job_id,
                        error_message,
                    )

                    return {
                        "job_id": job_id,
                        "project_id": project_id,
                        "status": "failed",
                        "error_message": error_message,
                    }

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
        # Final best-effort temporary cleanup.
        # Never target the final source file here: successful downloads
        # must remain available to the project.
        if temporary_directory and download_prefix:
            try:
                _cleanup_download_files(
                    temporary_directory,
                    download_prefix,
                )

            except DownloadCleanupError as cleanup_error:
                print(
                    f"[DOWNLOAD] Final temporary cleanup warning "
                    f"for job {job_id}: {cleanup_error}"
                )
