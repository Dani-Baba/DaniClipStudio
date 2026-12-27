
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.services.storage_service import get_project_directory
from app.services.runtime_manager import resolve_executable


DEFAULT_SCENE_THRESHOLD = 10.0
DEFAULT_SAMPLE_INTERVAL = 5
DEFAULT_FRAME_WIDTH = 320
DEFAULT_SCENE_CLUSTER_SECONDS = 1.5


def _get_tool_path(tool_name: str) -> str:
    tool_path = resolve_executable(tool_name)

    if not tool_path:
        raise RuntimeError(
            f"{tool_name} was not found. Please make sure FFmpeg "
            "is available in the DaniClip Runtime folder or system PATH."
        )

    return tool_path


def _run_command(
    command: list[str],
    timeout: int = 3600,
) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Visual analysis timed out.") from exc
    except OSError as exc:
        raise RuntimeError(
            f"Could not execute FFmpeg command: {exc}"
        ) from exc

    if result.returncode != 0:
        error_text = (
            result.stderr or result.stdout or "Unknown FFmpeg error"
        )[-4000:]

        raise RuntimeError(
            f"FFmpeg command failed:\n{error_text}"
        )

    return result


def _probe_video(
    source_path: Path,
    ffprobe_path: str,
) -> dict[str, Any]:
    command = [
        ffprobe_path,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,width,height",
        "-of",
        "json",
        str(source_path),
    ]

    result = _run_command(command, timeout=60)

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "FFprobe returned invalid video metadata."
        ) from exc

    duration = float(
        data.get("format", {}).get("duration") or 0
    )

    video_stream = next(
        (
            stream
            for stream in data.get("streams", [])
            if stream.get("codec_type") == "video"
        ),
        None,
    )

    if not video_stream:
        raise RuntimeError(
            "The source file does not contain a video stream."
        )

    if duration <= 0:
        raise RuntimeError(
            "Could not determine the source video duration."
        )

    return {
        "duration_seconds": duration,
        "width": int(video_stream.get("width") or 0),
        "height": int(video_stream.get("height") or 0),
    }


def _detect_scenes(
    source_path: Path,
    ffmpeg_path: str,
    threshold: float,
) -> list[dict[str, float]]:
    command = [
        ffmpeg_path,
        "-hide_banner",
        "-loglevel",
        "info",
        "-i",
        str(source_path),
        "-vf",
        f"scdet=threshold={threshold}:sc_pass=1",
        "-an",
        "-f",
        "null",
        "-",
    ]

    result = _run_command(command)

    pattern = re.compile(
        r"lavfi\.scd\.score:\s*([0-9]+(?:\.[0-9]+)?),\s*"
        r"lavfi\.scd\.time:\s*([0-9]+(?:\.[0-9]+)?)"
    )

    scenes = []

    for match in pattern.finditer(result.stderr):
        score = float(match.group(1))
        timestamp = float(match.group(2))

        scenes.append({
            "timestamp_seconds": round(timestamp, 3),
            "scene_change_score": round(score, 3),
        })

    scenes.sort(
        key=lambda item: item["timestamp_seconds"]
    )

    return scenes


def _cluster_scene_changes(
    scenes: list[dict[str, float]],
    cluster_window_seconds: float = DEFAULT_SCENE_CLUSTER_SECONDS,
) -> list[dict[str, Any]]:
    """
    Group nearby FFmpeg scene detections into representative events.

    The strongest detection represents each cluster. Raw detections
    remain available in the original analysis report.
    """

    if cluster_window_seconds <= 0:
        raise ValueError(
            "cluster_window_seconds must be greater than zero."
        )

    if not scenes:
        return []

    sorted_scenes = sorted(
        scenes,
        key=lambda item: item["timestamp_seconds"],
    )

    clusters: list[list[dict[str, float]]] = []
    current_cluster = [sorted_scenes[0]]

    for scene in sorted_scenes[1:]:
        previous_timestamp = (
            current_cluster[-1]["timestamp_seconds"]
        )

        current_timestamp = scene["timestamp_seconds"]

        if (
            current_timestamp - previous_timestamp
            <= cluster_window_seconds
        ):
            current_cluster.append(scene)
        else:
            clusters.append(current_cluster)
            current_cluster = [scene]

    clusters.append(current_cluster)

    clustered_events = []

    for cluster in clusters:
        strongest_detection = max(
            cluster,
            key=lambda item: item["scene_change_score"],
        )

        timestamps = [
            item["timestamp_seconds"]
            for item in cluster
        ]

        clustered_events.append({
            "timestamp_seconds": strongest_detection[
                "timestamp_seconds"
            ],
            "scene_change_score": strongest_detection[
                "scene_change_score"
            ],
            "cluster_start_seconds": round(min(timestamps), 3),
            "cluster_end_seconds": round(max(timestamps), 3),
            "raw_detection_count": len(cluster),
            "raw_detection_timestamps": timestamps,
        })

    return clustered_events


def _extract_sample_frames(
    source_path: Path,
    frames_directory: Path,
    ffmpeg_path: str,
    sample_interval: int,
    frame_width: int,
) -> list[dict[str, Any]]:
    frames_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    for old_frame in frames_directory.glob("sample_*.jpg"):
        old_frame.unlink()

    output_pattern = (
        frames_directory / "sample_%05d.jpg"
    )

    command = [
        ffmpeg_path,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source_path),
        "-vf",
        f"fps=1/{sample_interval},scale={frame_width}:-2",
        "-q:v",
        "3",
        "-an",
        "-y",
        str(output_pattern),
    ]

    _run_command(command)

    frame_files = sorted(
        frames_directory.glob("sample_*.jpg")
    )

    frames = []

    for index, frame_path in enumerate(frame_files):
        frames.append({
            "timestamp_seconds": index * sample_interval,
            "file_path": str(frame_path.resolve()),
        })

    return frames


def _analyze_video_single_pass(
    source_path: Path,
    frames_directory: Path,
    ffmpeg_path: str,
    threshold: float,
    sample_interval: int,
    frame_width: int,
) -> tuple[list[dict[str, float]], list[dict[str, Any]]]:
    """Detect scenes and extract sample frames from one shared decode."""

    frames_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    for old_frame in frames_directory.glob("sample_*.jpg"):
        old_frame.unlink()

    output_pattern = frames_directory / "sample_%05d.jpg"

    filter_graph = (
        "[0:v]split=2[scene][sample];"
        f"[scene]scdet=threshold={threshold}:sc_pass=1[sceneout];"
        f"[sample]fps=1/{sample_interval},scale={frame_width}:-2[sampleout]"
    )

    command = [
        ffmpeg_path,
        "-hide_banner",
        "-loglevel",
        "info",
        "-i",
        str(source_path),
        "-filter_complex",
        filter_graph,
        "-map",
        "[sceneout]",
        "-an",
        "-f",
        "null",
        "-",
        "-map",
        "[sampleout]",
        "-an",
        "-q:v",
        "3",
        "-f",
        "image2",
        "-y",
        str(output_pattern),
    ]

    result = _run_command(command)

    pattern = re.compile(
        r"lavfi\.scd\.score:\s*([0-9]+(?:\.[0-9]+)?),\s*"
        r"lavfi\.scd\.time:\s*([0-9]+(?:\.[0-9]+)?)"
    )

    scenes = []

    for match in pattern.finditer(result.stderr):
        scenes.append({
            "timestamp_seconds": round(float(match.group(2)), 3),
            "scene_change_score": round(float(match.group(1)), 3),
        })

    scenes.sort(
        key=lambda item: item["timestamp_seconds"]
    )

    frame_files = sorted(
        frames_directory.glob("sample_*.jpg")
    )

    frames = []

    for index, frame_path in enumerate(frame_files):
        frames.append({
            "timestamp_seconds": index * sample_interval,
            "file_path": str(frame_path.resolve()),
        })

    return scenes, frames


def analyze_video(
    project_id: int,
    source_video_path: str | Path,
    scene_threshold: float = DEFAULT_SCENE_THRESHOLD,
    sample_interval_seconds: int = DEFAULT_SAMPLE_INTERVAL,
    frame_width: int = DEFAULT_FRAME_WIDTH,
    scene_cluster_seconds: float = DEFAULT_SCENE_CLUSTER_SECONDS,
) -> dict[str, Any]:
    """
    Analyze a project's source video using lightweight FFmpeg operations.

    Detects scene changes, groups nearby detections, and extracts
    low-resolution representative frames.

    This service does not perform semantic AI interpretation.
    """

    analysis_start = time.perf_counter()

    if not isinstance(project_id, int) or project_id <= 0:
        raise ValueError(
            "project_id must be a positive integer."
        )

    if scene_threshold <= 0:
        raise ValueError(
            "scene_threshold must be greater than zero."
        )

    if sample_interval_seconds <= 0:
        raise ValueError(
            "sample_interval_seconds must be greater than zero."
        )

    if frame_width < 64:
        raise ValueError(
            "frame_width must be at least 64 pixels."
        )

    if scene_cluster_seconds <= 0:
        raise ValueError(
            "scene_cluster_seconds must be greater than zero."
        )

    source_path = (
        Path(source_video_path)
        .expanduser()
        .resolve()
    )

    if not source_path.is_file():
        raise FileNotFoundError(
            f"Source video not found: {source_path}"
        )

    ffmpeg_path = _get_tool_path("ffmpeg")
    ffprobe_path = _get_tool_path("ffprobe")

    project_directory = get_project_directory(project_id)

    analysis_directory = project_directory / "analysis"
    frames_directory = analysis_directory / "frames"
    results_directory = analysis_directory / "results"

    frames_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    results_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    stage_start = time.perf_counter()
    video_info = _probe_video(
        source_path,
        ffprobe_path,
    )
    probe_seconds = time.perf_counter() - stage_start

    stage_start = time.perf_counter()
    raw_scenes, frames = _analyze_video_single_pass(
        source_path=source_path,
        frames_directory=frames_directory,
        ffmpeg_path=ffmpeg_path,
        threshold=scene_threshold,
        sample_interval=sample_interval_seconds,
        frame_width=frame_width,
    )
    single_pass_seconds = time.perf_counter() - stage_start

    stage_start = time.perf_counter()
    clustered_scenes = _cluster_scene_changes(
        scenes=raw_scenes,
        cluster_window_seconds=scene_cluster_seconds,
    )
    clustering_seconds = time.perf_counter() - stage_start

    total_analysis_seconds = time.perf_counter() - analysis_start

    report = {
        "project_id": project_id,
        "analysis_type": "offline_visual_signal_analysis",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_video": str(source_path),
        "video": video_info,
        "performance": {
            "probe_seconds": round(probe_seconds, 3),
            "single_pass_seconds": round(
                single_pass_seconds, 3
            ),
            "clustering_seconds": round(clustering_seconds, 3),
            "decode_passes": 1,
            "total_analysis_seconds": round(
                total_analysis_seconds, 3
            ),
        },
        "settings": {
            "scene_threshold": scene_threshold,
            "sample_interval_seconds": sample_interval_seconds,
            "frame_width": frame_width,
            "scene_cluster_seconds": scene_cluster_seconds,
        },
        "summary": {
            "raw_scene_detection_count": len(raw_scenes),
            "scene_change_count": len(clustered_scenes),
            "sampled_frame_count": len(frames),
        },
        "raw_scene_detections": raw_scenes,
        "scene_changes": clustered_scenes,
        "sampled_frames": frames,
    }

    report_path = (
        results_directory / "visual_analysis.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    report["report_path"] = str(
        report_path.resolve()
    )

    print(
        "[VISUAL] Timings: "
        f"probe={probe_seconds:.2f}s, "
        f"single_pass={single_pass_seconds:.2f}s, "
        f"clustering={clustering_seconds:.2f}s, "
        f"total={total_analysis_seconds:.2f}s"
    )

    return report
