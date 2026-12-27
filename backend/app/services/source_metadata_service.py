from urllib.parse import urlparse

import yt_dlp
from yt_dlp.utils import DownloadError

from app.services.runtime_manager import resolve_executable


SUPPORTED_PLATFORMS = {
    "youtube": (
        "youtube.com",
        "youtu.be",
    ),
    "twitch": (
        "twitch.tv",
    ),
    "kick": (
        "kick.com",
    ),
    "facebook": (
        "facebook.com",
        "fb.watch",
    ),
    "instagram": (
        "instagram.com",
    ),
    "tiktok": (
        "tiktok.com",
    ),
}


class SourceValidationError(Exception):
    """Raised when a video source URL is invalid or unsupported."""


class SourceMetadataError(Exception):
    """Raised when video metadata cannot be retrieved."""


def identify_source(url: str) -> str:
    """
    Identify the supported platform from a video URL.
    """

    if not isinstance(url, str) or not url.strip():
        raise SourceValidationError("A video URL is required.")

    try:
        parsed = urlparse(url.strip())
    except ValueError as exc:
        raise SourceValidationError("Invalid video URL.") from exc

    if parsed.scheme.lower() not in ("http", "https"):
        raise SourceValidationError(
            "Only HTTP and HTTPS video URLs are supported."
        )

    if not parsed.hostname or parsed.username or parsed.password:
        raise SourceValidationError("Invalid video URL.")

    hostname = parsed.hostname.lower().rstrip(".")

    if parsed.port not in (None, 80, 443):
        raise SourceValidationError("Custom URL ports are not supported.")

    for platform, domains in SUPPORTED_PLATFORMS.items():
        for domain in domains:
            if hostname == domain or hostname.endswith("." + domain):
                return platform

    raise SourceValidationError(
        "This video platform is not currently supported."
    )


def extract_video_metadata(url: str) -> dict:
    """
    Retrieve video metadata without downloading the video.
    """

    source_type = identify_source(url)

    node_path = resolve_executable("node")

    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "retries": 1,
        "remote_components": [
            "ejs:github"
        ],
    }

    if node_path:
        options["js_runtimes"] = {
            "node": {
                "path": node_path
            }
        }

    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            info = downloader.extract_info(
                url.strip(),
                download=False
            )

        if not info:
            raise SourceMetadataError(
                "No video metadata was returned by the source."
            )

        if info.get("_type") in ("playlist", "multi_video"):
            raise SourceMetadataError(
                "Playlist and multi-video URLs are not supported yet."
            )

        title = info.get("title")

        if not title:
            raise SourceMetadataError(
                "The source did not provide a video title."
            )

        return {
            "source_type": source_type,
            "title": title,
            "duration": info.get("duration"),
            "uploader": info.get("uploader"),
            "source_url": info.get("webpage_url") or url.strip(),
        }

    except SourceValidationError:
        raise

    except SourceMetadataError:
        raise

    except Exception as exc:
        raise SourceMetadataError(
            "Unable to retrieve video metadata. "
            "The video may be private, unavailable, restricted, "
            "or unsupported."
        ) from exc