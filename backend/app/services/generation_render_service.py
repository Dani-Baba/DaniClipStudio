import time
import threading
import tempfile
import queue
import json
import re

import subprocess
from datetime import datetime, timezone
from pathlib import Path
from app.services.runtime_manager import resolve_executable
from sqlmodel import Session, select

from app.database import engine
from app.models.project import Project
from app.models.processing_job import ProcessingJob
from app.models.generated_clip import GeneratedClip
from app.models.project_generation_settings import ProjectGenerationSettings
from app.models.original_transcript import OriginalTranscript
from app.models.transcript_word import TranscriptWord
from app.services.storage_service import (
    ensure_project_storage,
    get_project_directory,
)
from app.services.viral_moment_detection_service import detect_viral_moments
from app.services.processing_worker_service import mark_job_failed
from app.services.caption_render_service import (
    build_ass_file as build_configured_ass_file,
)
from app.services.render_config_resolver import resolve_render_config


ACTIVE_LAYOUT = "blur_background"


def _ffmpeg_path() -> str:
    path = resolve_executable("ffmpeg")
    if not path:
        raise RuntimeError(
            "FFmpeg was not found in DaniClip Runtime or system PATH."
        )
    return path


def _ffprobe_path() -> str:
    path = resolve_executable("ffprobe")
    if not path:
        raise RuntimeError(
            "FFprobe was not found in DaniClip Runtime or system PATH."
        )
    return path


def _normalize_layout(layout: str | None) -> str:
    """
    Only Blur Background is currently implemented.
    Legacy layout values are normalized for compatibility.
    """
    return ACTIVE_LAYOUT


def _probe_source_dimensions(source: Path) -> tuple[int, int]:
    if not source.is_file():
        raise RuntimeError("Source video file was not found.")

    command = [
        _ffprobe_path(),
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "csv=s=x:p=0",
        str(source),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Could not detect source video resolution: "
            f"{result.stderr[-1200:]}"
        )

    try:
        width_text, height_text = result.stdout.strip().split("x", 1)
        width = int(width_text)
        height = int(height_text)
    except (ValueError, TypeError):
        raise RuntimeError(
            "FFprobe returned invalid source video dimensions."
        )

    if width < 2 or height < 2:
        raise RuntimeError("Source video dimensions are invalid.")

    return width, height


def _even_dimension(value: float) -> int:
    result = int(value)
    result -= result % 2
    return max(2, result)


def _dimensions(
    video_format: str,
    quality: str = "1080p",
    source_path: Path | None = None,
) -> tuple[int, int]:
    """
    Output dimensions are calculated from the source video.
    The legacy quality argument is intentionally ignored.
    Output will never exceed source width or height.
    """

    if source_path is None:
        raise RuntimeError(
            "Source video is required to determine output resolution."
        )

    source_width, source_height = _probe_source_dimensions(source_path)

    ratios = {
        "9:16": 9 / 16,
        "16:9": 16 / 9,
        "1:1": 1.0,
    }

    if video_format not in ratios:
        raise RuntimeError("Unsupported video format.")

    target_ratio = ratios[video_format]
    source_ratio = source_width / source_height

    if source_ratio > target_ratio:
        output_height = source_height
        output_width = output_height * target_ratio
    else:
        output_width = source_width
        output_height = output_width / target_ratio

    width = min(source_width, _even_dimension(output_width))
    height = min(source_height, _even_dimension(output_height))

    width = max(2, width - width % 2)
    height = max(2, height - height % 2)

    return width, height


def _safe_filename(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]+", "_", value)
    return value.strip("_")[:60] or "clip"


def _escape_filter_path(path: Path) -> str:
    value = str(path.resolve()).replace("\\", "/")
    value = value.replace(":", r"\:")
    value = value.replace("'", r"\'")
    value = value.replace(",", r"\,")
    value = value.replace("[", r"\[")
    value = value.replace("]", r"\]")
    return value


def _build_ass_file(
    output_path: Path,
    words: list[TranscriptWord],
    clip_start: float,
    clip_end: float,
    style: str,
    width: int,
    height: int,
    position: str = "bottom",
) -> None:
    def timestamp(seconds: float) -> str:
        seconds = max(0.0, seconds)
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        whole = int(seconds % 60)
        centiseconds = int((seconds - int(seconds)) * 100)

        return (
            f"{hours}:{minutes:02d}:{whole:02d}."
            f"{centiseconds:02d}"
        )

    font_size = max(18, int(width * 0.045))
    outline = max(2, int(font_size * 0.08))
    bold = 1 if style in ("bold", "viral", "highlight") else 0

    position_settings = {
        "top": (8, int(height * 0.08)),
        "center": (5, int(height * 0.04)),
        "bottom": (2, int(height * 0.12)),
    }

    alignment, margin_v = position_settings.get(
        position,
        position_settings["bottom"],
    )

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,{bold},0,1,{outline},1,{alignment},50,50,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events = []

    selected = [
        word for word in words
        if word.start_time < clip_end and word.end_time > clip_start
    ]

    groups = []
    current = []

    for word in selected:
        current.append(word)

        text = word.word.strip()
        boundary = (
            len(current) >= 5
            or text.endswith((".", "!", "?", ","))
        )

        if boundary:
            groups.append(current)
            current = []

    if current:
        groups.append(current)

    for group in groups:
        text = " ".join(word.word.strip() for word in group).strip()

        if not text:
            continue

        start = max(0.0, group[0].start_time - clip_start)
        end = min(
            clip_end - clip_start,
            group[-1].end_time - clip_start,
        )

        if end <= start:
            continue

        text = (
            text.replace("\\", r"\\")
            .replace("{", r"\{")
            .replace("}", r"\}")
        )

        events.append(
            f"Dialogue: 0,{timestamp(start)},{timestamp(end)},"
            f"Default,,0,0,0,,{text}"
        )

    output_path.write_text(
        header + "\n".join(events) + "\n",
        encoding="utf-8",
    )


def _build_video_filter(
    video_format: str,
    quality: str,
    layout: str,
    subtitle_path: Path | None,
    source_path: Path,
    caption_config: dict | None = None,
    glass_mask_path: Path | None = None,
    glass_overlay_path: Path | None = None,
    glass_enable: str | None = None,
    glass_box: tuple[int, int, int, int] | None = None,
) -> str:
    """
    Builds the video filter graph.

    Box captions now use their own ASS background rendering.
    No fixed-size external glass panel is overlaid.

    The optional glass arguments are retained for compatibility
    with any older internal callers, but are intentionally unused.
    """

    width, height = _dimensions(
        video_format,
        quality,
        source_path,
    )

    layout = _normalize_layout(layout)

    filters = (
        f"[0:v]split[foreground][background];"
        f"[background]scale={width}:{height}:"
        f"force_original_aspect_ratio=increase,"
        f"crop={width}:{height},boxblur=18:8[blurred];"
        f"[foreground]scale={width}:{height}:"
        f"force_original_aspect_ratio=decrease[main];"
        f"[blurred][main]overlay="
        f"(W-w)/2:(H-h)/2[layoutout];"
    )

    current_label = "layoutout"

    if subtitle_path is not None:
        escaped = _escape_filter_path(subtitle_path)
        filters += (
            f"[{current_label}]subtitles="
            f"filename='{escaped}'[vout]"
        )
    else:
        filters += f"[{current_label}]null[vout]"

    return filters


def _make_metadata(
    transcript_excerpt: str,
    clip_number: int,
) -> tuple[str, str, list[str]]:
    excerpt = re.sub(r"\s+", " ", transcript_excerpt).strip()
    words = excerpt.split()

    title = " ".join(words[:9]).strip(" .,!?")

    if not title:
        title = f"Highlight {clip_number}"

    if len(title) > 85:
        title = title[:82].rsplit(" ", 1)[0] + "..."

    description = (
        f"Highlight from the original video. "
        f"{excerpt[:350]}".strip()
    )

    common_tags = ["shorts", "highlights", "viralclips"]
    keywords = re.findall(r"[a-zA-Z0-9]{4,}", excerpt.lower())

    tags = list(dict.fromkeys(common_tags + keywords))[:12]

    return title, description, tags


def _render_clip(
    source: Path,
    output: Path,
    start: float,
    end: float,
    video_format: str,
    quality: str,
    layout: str,
    subtitle_path: Path | None,
    caption_config: dict | None = None,
    progress_callback=None,
) -> None:
    """
    Render one clip.

    Box panel backgrounds are rendered by the ASS subtitle file.
    This function no longer creates a single fixed-size glass panel.
    """

    duration = end - start

    if duration <= 0:
        raise RuntimeError("Invalid clip duration.")

    video_filter = _build_video_filter(
        video_format,
        quality,
        layout,
        subtitle_path,
        source,
        caption_config,
    )

    command = [
        _ffmpeg_path(),
        "-y",
        "-ss", f"{start:.3f}",
        "-i", str(source),
        "-t", f"{duration:.3f}",
        "-filter_complex", video_filter,
        "-map", "[vout]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-threads", "2",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        "-progress", "pipe:1",
        "-nostats",
        str(output),
    ]

    process = None
    stderr_file = tempfile.TemporaryFile(
        mode="w+t",
        encoding="utf-8",
        errors="replace",
    )

    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=stderr_file,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )

        progress_lines = queue.Queue()

        def read_progress_output():
            try:
                if process.stdout:
                    for line in process.stdout:
                        progress_lines.put(line)
            finally:
                progress_lines.put(None)

        reader = threading.Thread(
            target=read_progress_output,
            name="ffmpeg-progress-reader",
            daemon=True,
        )
        reader.start()

        deadline = time.monotonic() + 3600
        output_time_us = None
        output_time_text = None
        stdout_finished = False

        while not stdout_finished:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise subprocess.TimeoutExpired(command, 3600)

            try:
                line = progress_lines.get(
                    timeout=min(0.25, remaining)
                )
            except queue.Empty:
                continue

            if line is None:
                stdout_finished = True
                continue

            key, separator, value = line.strip().partition("=")

            if not separator:
                continue

            if key == "out_time_us":
                try:
                    output_time_us = int(value)
                except ValueError:
                    output_time_us = None

            elif key == "out_time":
                output_time_text = value

            elif key == "progress" and progress_callback:
                elapsed_seconds = None

                if output_time_us is not None:
                    elapsed_seconds = output_time_us / 1_000_000

                elif output_time_text:
                    match = re.match(
                        r"^(\d+):(\d+):(\d+(?:\.\d+)?)$",
                        output_time_text,
                    )

                    if match:
                        hours, minutes, seconds = match.groups()
                        elapsed_seconds = (
                            int(hours) * 3600
                            + int(minutes) * 60
                            + float(seconds)
                        )

                if elapsed_seconds is not None:
                    percent = (
                        elapsed_seconds / duration
                    ) * 100

                    progress_callback(
                        max(0.0, min(100.0, percent))
                    )

        remaining = deadline - time.monotonic()

        if remaining <= 0:
            raise subprocess.TimeoutExpired(command, 3600)

        return_code = process.wait(timeout=remaining)

        stderr_file.seek(0)
        error_text = stderr_file.read()

        if (
            return_code != 0
            or not output.is_file()
            or output.stat().st_size <= 0
        ):
            output.unlink(missing_ok=True)

            error = (
                error_text[-2500:]
                if error_text
                else "Unknown FFmpeg error."
            )

            raise RuntimeError(
                f"FFmpeg rendering failed: {error}"
            )

    except subprocess.TimeoutExpired:
        if process and process.poll() is None:
            process.kill()
            process.wait()

        stderr_file.seek(0)
        error_text = stderr_file.read()
        output.unlink(missing_ok=True)

        detail = (
            error_text[-2500:]
            if error_text
            else "No additional FFmpeg error details."
        )

        raise RuntimeError(
            f"FFmpeg rendering timed out after 3600 seconds. {detail}"
        )

    except Exception:
        if process and process.poll() is None:
            process.kill()
            process.wait()

        output.unlink(missing_ok=True)
        raise

    finally:
        if process and process.stdout:
            process.stdout.close()

        stderr_file.close()


def _update_job_progress(
    job_id: int,
    progress: int,
    completed_clips: int | None = None,
    total_clips: int | None = None,
) -> None:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job:
            raise RuntimeError("Processing job disappeared.")

        job.progress = max(0, min(100, int(progress)))

        if completed_clips is not None:
            job.completed_clips = completed_clips

        if total_clips is not None:
            job.total_clips = total_clips

        session.add(job)
        session.commit()


def _make_render_progress_callback(
    job_id: int,
    progress_start: float,
    progress_span: float,
    completed_clips: int,
    total_clips: int,
):
    last_progress = int(progress_start)

    def on_render_progress(render_percent: float) -> None:
        nonlocal last_progress

        mapped_progress = progress_start + (
            progress_span * max(0.0, min(100.0, render_percent)) / 100.0
        )
        current_progress = max(
            int(progress_start),
            min(99, int(mapped_progress)),
        )

        if current_progress > last_progress:
            _update_job_progress(
                job_id,
                current_progress,
                completed_clips=completed_clips,
                total_clips=total_clips,
            )
            last_progress = current_progress

    return on_render_progress


def process_generation_job(job_id: int) -> dict:
    with Session(engine) as session:
        job = session.get(ProcessingJob, job_id)

        if not job:
            raise RuntimeError(
                f"Generation job {job_id} not found."
            )

        if job.job_type != "generation":
            raise RuntimeError("Job is not a generation job.")

        if job.status != "queued":
            return {
                "status": job.status,
                "job_id": job_id,
            }

        job.status = "processing"
        job.progress = 1
        job.started_at = datetime.now(timezone.utc)

        session.add(job)
        session.commit()

        project = session.get(Project, job.project_id)

        settings = session.exec(
            select(ProjectGenerationSettings).where(
                ProjectGenerationSettings.project_id == job.project_id
            )
        ).first()

        if not project:
            raise RuntimeError("Project not found.")

        if not settings:
            raise RuntimeError(
                "Generation settings have not been saved."
            )

        source_path = Path(
            project.source_path or ""
        ).expanduser()

        if not source_path.is_file():
            raise RuntimeError(
                "Project source video is missing. "
                "Download or upload the source first."
            )

        settings_data = {
            "clip_duration": settings.clip_duration,
            "number_of_clips": settings.number_of_clips,
            "video_format": settings.video_format,
            "caption_language": settings.caption_language,
            "captions_enabled": settings.captions_enabled,
            "caption_style": settings.caption_style,
            "layout_template": ACTIVE_LAYOUT,
            "export_quality": settings.export_quality,
            "generate_titles": settings.generate_titles,
            "generate_descriptions": settings.generate_descriptions,
            "generate_tags": settings.generate_tags,
        }

        render_config = resolve_render_config(
            session,
            project_id=project.id,
        )
        render_config["captions"]["enabled"] = settings_data[
            "captions_enabled"
        ]
        settings_data["render_config"] = render_config

        project_id = project.id

    try:
        duration_ranges = {
            "15-30": (15.0, 30.0),
            "30-60": (30.0, 60.0),
            "60-90": (60.0, 90.0),
        }

        if settings_data["clip_duration"] not in duration_ranges:
            raise RuntimeError(
                "Choose a clip duration before generating clips."
            )

        min_duration, max_duration = duration_ranges[
            settings_data["clip_duration"]
        ]

        clip_count = int(settings_data["number_of_clips"])

        if clip_count not in (3, 5, 10):
            raise RuntimeError(
                "Choose 3, 5 or 10 clips before generation."
            )

        _update_job_progress(job_id, 5)

        analysis = detect_viral_moments(
            project_id,
            min_duration=min_duration,
            max_duration=max_duration,
        )

        candidates = (
            analysis.get("candidates", [])
            + analysis.get("visual_supported_candidates", [])
        )

        candidates.sort(
            key=lambda item: float(item.get("score", 0)),
            reverse=True,
        )

        selected = []

        for candidate in candidates:
            start = float(candidate.get("start_time", -1))
            end = float(candidate.get("end_time", -1))

            if start < 0 or end <= start:
                continue

            overlaps = any(
                start < existing["end_time"]
                and end > existing["start_time"]
                for existing in selected
            )

            if not overlaps:
                selected.append({
                    **candidate,
                    "start_time": start,
                    "end_time": end,
                })

            if len(selected) >= clip_count:
                break

        if not selected:
            raise RuntimeError(
                "No usable candidates were found. "
                "Complete transcript and visual fusion analysis first."
            )

        project_dir = get_project_directory(project_id)
        storage = ensure_project_storage(project_id)
        clips_dir = storage["clips"]

        fusion_path = (
            project_dir
            / "analysis"
            / "results"
            / "transcript_visual_fusion.json"
        )

        if not fusion_path.is_file():
            raise RuntimeError(
                "Transcript visual fusion report is missing."
            )

        fusion = json.loads(
            fusion_path.read_text(encoding="utf-8")
        )

        transcript_id = fusion.get(
            "transcript", {}
        ).get("transcript_id")

        with Session(engine) as session:
            transcript = session.get(
                OriginalTranscript,
                transcript_id,
            )

            if (
                not transcript
                or transcript.project_id != project_id
            ):
                raise RuntimeError(
                    "Original transcript linked to visual fusion was not found."
                )

            words = session.exec(
                select(TranscriptWord)
                .where(
                    TranscriptWord.transcript_id == transcript.id
                )
                .order_by(TranscriptWord.word_index)
            ).all()

        if settings_data["captions_enabled"] and not words:
            raise RuntimeError(
                "Caption generation is enabled but transcript words are unavailable."
            )

        created_clips = []
        total = len(selected)

        for index, candidate in enumerate(selected, start=1):
            start = candidate["start_time"]
            end = candidate["end_time"]
            subtitle_path = None

            if settings_data["captions_enabled"]:
                subtitle_path = (
                    storage["temporary"]
                    / f"generation_{job_id}_clip_{index}.ass"
                )

                width, height = _dimensions(
                    settings_data["video_format"],
                    settings_data["export_quality"],
                    source_path,
                )

                build_configured_ass_file(
                    subtitle_path,
                    words,
                    start,
                    end,
                    settings_data["render_config"]["captions"],
                    width,
                    height,
                )

            output_path = clips_dir / (
                f"job_{job_id}_clip_{index:02d}.mp4"
            )

            render_progress_callback = _make_render_progress_callback(
                job_id=job_id,
                progress_start=10 + ((index - 1) / total) * 90,
                progress_span=90 / total,
                completed_clips=index - 1,
                total_clips=total,
            )

            _update_job_progress(
                job_id,
                int(10 + ((index - 1) / total) * 90),
                completed_clips=index - 1,
                total_clips=total,
            )

            _render_clip(
                source_path,
                output_path,
                start,
                end,
                settings_data["video_format"],
                settings_data["export_quality"],
                ACTIVE_LAYOUT,
                subtitle_path,
                caption_config=settings_data["render_config"]["captions"],
                progress_callback=render_progress_callback,
            )

            excerpt = str(
                candidate.get("transcript_excerpt", "")
            )

            title, description, tags = _make_metadata(
                excerpt,
                index,
            )

            if not settings_data["generate_titles"]:
                title = f"Clip {index}"

            if not settings_data["generate_descriptions"]:
                description = ""

            if not settings_data["generate_tags"]:
                tags = []

            with Session(engine) as session:
                clip = GeneratedClip(
                    project_id=project_id,
                    job_id=job_id,
                    title=title,
                    file_path=str(output_path.resolve()),
                    description=description,
                    tags_json=json.dumps(
                        tags,
                        ensure_ascii=False,
                    ),
                    start_time=start,
                    end_time=end,
                    duration=end - start,
                    captions_enabled=settings_data["captions_enabled"],
                    caption_style=settings_data["caption_style"],
                    layout_template=ACTIVE_LAYOUT,
                    video_format=settings_data["video_format"],
                    export_quality=settings_data["export_quality"],
                    render_settings_json=json.dumps(
                        settings_data,
                        ensure_ascii=False,
                    ),
                    status="completed",
                )

                session.add(clip)
                session.commit()
                session.refresh(clip)

                created_clips.append(clip.id)

                job = session.get(ProcessingJob, job_id)
                job.completed_clips = index
                job.total_clips = total
                job.progress = int(10 + (index / total) * 90)

                session.add(job)
                session.commit()

            if subtitle_path:
                subtitle_path.unlink(missing_ok=True)

        with Session(engine) as session:
            job = session.get(ProcessingJob, job_id)
            job.status = "completed"
            job.progress = 100
            job.completed_at = datetime.now(timezone.utc)
            job.error_message = None

            session.add(job)
            session.commit()

        return {
            "status": "completed",
            "job_id": job_id,
            "project_id": project_id,
            "generated_clip_ids": created_clips,
            "generated_count": len(created_clips),
        }

    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        mark_job_failed(job_id, message)
        raise


def process_clip_rerender_job(job_id: int) -> dict:
    """
    Re-render one existing clip without modifying the source
    video or any other generated clip.
    """

    subtitle_path = None
    temporary_output = None
    final_output = None
    clip_id = None

    try:
        with Session(engine) as session:
            job = session.get(ProcessingJob, job_id)

            if not job:
                raise RuntimeError(
                    f"Re-render job {job_id} not found."
                )

            if job.job_type != "clip_rerender":
                raise RuntimeError(
                    "Job is not a clip re-render job."
                )

            if job.status != "queued":
                return {
                    "status": job.status,
                    "job_id": job_id,
                }

            project_id = job.project_id

            job.status = "processing"
            job.progress = 1
            job.started_at = datetime.now(timezone.utc)
            job.total_clips = 1
            job.completed_clips = 0

            session.add(job)
            session.commit()

            project = session.get(Project, project_id)

            if not project:
                raise RuntimeError("Project not found.")

            source_path = Path(
                project.source_path or ""
            ).expanduser()

            if not source_path.is_file():
                raise RuntimeError(
                    "Original project source video is missing."
                )

            storage = ensure_project_storage(project_id)
            clips_dir = Path(storage["clips"]).resolve()
            temporary_dir = Path(storage["temporary"]).resolve()

            request_path = (
                temporary_dir
                / f"clip_rerender_{job_id}.json"
            )

            if not request_path.is_file():
                raise RuntimeError(
                    "Re-render settings request file is missing."
                )

            request_data = json.loads(
                request_path.read_text(encoding="utf-8")
            )

            clip_id = request_data.get("clip_id")

            if (
                isinstance(clip_id, bool)
                or not isinstance(clip_id, int)
                or clip_id < 1
            ):
                raise RuntimeError(
                    "Invalid clip ID in re-render request."
                )

            clip = session.get(GeneratedClip, clip_id)

            if not clip or clip.project_id != project_id:
                raise RuntimeError(
                    "Generated clip does not belong to this project."
                )

            old_path = Path(clip.file_path).resolve(strict=True)

            if old_path.parent != clips_dir or not old_path.is_file():
                raise RuntimeError(
                    "Existing clip file is outside the project's clips directory."
                )

            if old_path.is_symlink():
                raise RuntimeError(
                    "Symbolic link clip paths are not allowed."
                )

            start = float(clip.start_time)
            end = float(clip.end_time)

            if start < 0 or end <= start:
                raise RuntimeError(
                    "Existing clip timestamps are invalid."
                )

            settings = {
                "captions_enabled": clip.captions_enabled,
                "caption_style": clip.caption_style,
                "layout_template": ACTIVE_LAYOUT,
                "video_format": clip.video_format,
                "export_quality": clip.export_quality,
                "caption_position": "bottom",
            }

            raw_settings = request_data.get("settings", {})

            if not isinstance(raw_settings, dict):
                raise RuntimeError(
                    "Invalid re-render settings."
                )

            allowed_values = {
                "captions_enabled": (True, False),
                "caption_style": (
                    "default",
                    "bold",
                    "viral",
                    "highlight",
                ),
                "layout_template": (
                    "blur_background",
                    "auto_detect",
                    "full_screen",
                    "streamer_gameplay",
                    "split_screen",
                ),
                "video_format": ("9:16", "16:9", "1:1"),
                "export_quality": ("720p", "1080p"),
                "caption_position": ("top", "center", "bottom"),
            }

            for key, allowed in allowed_values.items():
                if key not in raw_settings:
                    continue

                value = raw_settings[key]

                if value not in allowed:
                    raise RuntimeError(
                        f"Invalid value for re-render setting: {key}"
                    )

                settings[key] = value

            settings["layout_template"] = ACTIVE_LAYOUT

            if not settings["captions_enabled"]:
                settings["caption_position"] = "bottom"

            try:
                render_settings = json.loads(
                    clip.render_settings_json or "{}"
                )
            except (TypeError, ValueError):
                render_settings = {}

            if not isinstance(render_settings, dict):
                render_settings = {}

            request_config = raw_settings.get("render_config")

            if (
                isinstance(request_config, dict)
                and isinstance(request_config.get("captions"), dict)
            ):
                saved_config = request_config
            else:
                # Project settings are authoritative when no valid
                # render configuration is explicitly supplied.
                # Do not fall back to stale per-clip render settings.
                saved_config = resolve_render_config(
                    session,
                    project_id=project_id,
                )

            if (
                not isinstance(saved_config, dict)
                or not isinstance(saved_config.get("captions"), dict)
            ):
                raise RuntimeError(
                    "Could not load a valid project render configuration."
                )

            render_config = json.loads(json.dumps(saved_config))

            render_config["captions"]["enabled"] = settings[
                "captions_enabled"
            ]

            if "caption_position" in raw_settings:
                render_config["captions"]["position"] = settings[
                    "caption_position"
                ]

            render_settings.update(settings)
            render_settings["render_config"] = render_config
            settings["render_config"] = render_config

            project_dir = get_project_directory(project_id)

            fusion_path = (
                project_dir
                / "analysis"
                / "results"
                / "transcript_visual_fusion.json"
            )

            transcript_words = []

            if settings["captions_enabled"]:
                if not fusion_path.is_file():
                    raise RuntimeError(
                        "Transcript visual fusion report is missing."
                    )

                fusion = json.loads(
                    fusion_path.read_text(encoding="utf-8")
                )

                transcript_id = fusion.get(
                    "transcript", {}
                ).get("transcript_id")

                transcript = session.get(
                    OriginalTranscript,
                    transcript_id,
                )

                if (
                    not transcript
                    or transcript.project_id != project_id
                ):
                    raise RuntimeError(
                        "Original transcript was not found."
                    )

                transcript_words = session.exec(
                    select(TranscriptWord)
                    .where(
                        TranscriptWord.transcript_id == transcript.id
                    )
                    .order_by(TranscriptWord.word_index)
                ).all()

                if not transcript_words:
                    raise RuntimeError(
                        "Transcript words are unavailable for captions."
                    )

            clip_title = clip.title

        _update_job_progress(job_id, 10)

        width, height = _dimensions(
            settings["video_format"],
            settings["export_quality"],
            source_path,
        )

        if settings["captions_enabled"]:
            subtitle_path = (
                temporary_dir
                / f"clip_rerender_{job_id}.ass"
            )

            build_configured_ass_file(
                subtitle_path,
                transcript_words,
                start,
                end,
                settings["render_config"]["captions"],
                width,
                height,
            )

        _update_job_progress(job_id, 20)

        temporary_output = (
            clips_dir
            / f".clip_{clip_id}_rerender_{job_id}.tmp.mp4"
        )

        final_output = (
            clips_dir
            / f"clip_{clip_id}_render_{job_id}.mp4"
        )

        render_progress_callback = _make_render_progress_callback(
            job_id=job_id,
            progress_start=20,
            progress_span=70,
            completed_clips=0,
            total_clips=1,
        )

        _render_clip(
            source_path,
            temporary_output,
            start,
            end,
            settings["video_format"],
            settings["export_quality"],
            ACTIVE_LAYOUT,
            subtitle_path,
            caption_config=settings["render_config"]["captions"],
            progress_callback=render_progress_callback,
        )

        if (
            not temporary_output.is_file()
            or temporary_output.stat().st_size <= 0
        ):
            raise RuntimeError(
                "Re-render did not produce a valid MP4 file."
            )

        _update_job_progress(job_id, 90)

        temporary_output.replace(final_output)

        old_file_to_remove = None

        with Session(engine) as session:
            clip = session.get(GeneratedClip, clip_id)

            if not clip or clip.project_id != project_id:
                raise RuntimeError(
                    "Clip record disappeared during re-render."
                )

            current_old_path = Path(
                clip.file_path
            ).resolve(strict=True)

            if current_old_path.parent != clips_dir:
                raise RuntimeError(
                    "Existing clip path failed the safety check."
                )

            clip.file_path = str(final_output.resolve())
            clip.job_id = job_id
            clip.captions_enabled = settings["captions_enabled"]
            clip.caption_style = settings["caption_style"]
            clip.layout_template = ACTIVE_LAYOUT
            clip.video_format = settings["video_format"]
            clip.export_quality = settings["export_quality"]
            clip.status = "completed"
            clip.render_settings_json = json.dumps(
                render_settings,
                ensure_ascii=False,
            )

            session.add(clip)
            session.commit()

            if current_old_path != final_output.resolve():
                old_file_to_remove = current_old_path

            job = session.get(ProcessingJob, job_id)
            job.progress = 100
            job.completed_clips = 1
            job.total_clips = 1
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            job.error_message = None

            session.add(job)
            session.commit()

        if old_file_to_remove and old_file_to_remove.is_file():
            try:
                old_file_to_remove.unlink()
            except OSError as cleanup_error:
                print(
                    "[RERENDER] Old clip cleanup warning: "
                    f"{cleanup_error}"
                )

        return {
            "status": "completed",
            "job_id": job_id,
            "project_id": project_id,
            "clip_id": clip_id,
            "title": clip_title,
            "file_path": str(final_output.resolve()),
        }

    except Exception as exc:
        if temporary_output:
            try:
                temporary_output.unlink(missing_ok=True)
            except OSError:
                pass

        if final_output:
            try:
                with Session(engine) as session:
                    clip = session.get(
                        GeneratedClip,
                        clip_id,
                    ) if clip_id else None

                    if (
                        not clip
                        or Path(clip.file_path).resolve()
                        != final_output.resolve()
                    ):
                        final_output.unlink(missing_ok=True)
            except Exception:
                pass

        message = f"{type(exc).__name__}: {exc}"

        try:
            mark_job_failed(job_id, message)
        except Exception:
            pass

        raise

    finally:
        if subtitle_path:
            try:
                subtitle_path.unlink(missing_ok=True)
            except OSError:
                pass
