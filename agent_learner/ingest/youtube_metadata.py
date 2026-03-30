from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

import yt_dlp


@dataclass
class VideoMetadata:
    video_id: str
    title: str
    description: str
    channel_name: str
    channel_url: str
    upload_date: str
    duration_seconds: int
    duration_formatted: str
    view_count: int
    like_count: Optional[int]
    tags: list[str]
    categories: list[str]
    thumbnail_url: str
    webpage_url: str
    chapters: list[dict] = field(default_factory=list)


_VIDEO_ID_PATTERNS = [
    re.compile(r"(?:youtu\.be/)([a-zA-Z0-9_-]{11})"),
    re.compile(r"(?:youtube\.com/(?:watch\?.*v=|embed/|v/|shorts/))([a-zA-Z0-9_-]{11})"),
    re.compile(r"^([a-zA-Z0-9_-]{11})$"),
]


def parse_video_id(url: str) -> str:
    for pattern in _VIDEO_ID_PATTERNS:
        match = pattern.search(url)
        if match:
            return match.group(1)
    raise ValueError(f"Could not extract video ID from: {url}")


def _format_duration(seconds: int) -> str:
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _format_upload_date(raw: str | None) -> str:
    if not raw or len(raw) != 8:
        return ""
    return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"


def _extract_chapters(info: dict) -> list[dict]:
    raw_chapters = info.get("chapters") or []
    chapters = []
    for ch in raw_chapters:
        chapters.append({
            "title": ch.get("title", ""),
            "start_time": ch.get("start_time", 0),
            "end_time": ch.get("end_time", 0),
        })
    return chapters


def extract_metadata(url: str) -> VideoMetadata:
    opts = {
        "extract_flat": False,
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise RuntimeError(f"Failed to extract metadata: {exc}") from exc

    if info is None:
        raise RuntimeError(f"No metadata returned for URL: {url}")

    duration = info.get("duration") or 0

    return VideoMetadata(
        video_id=info.get("id", parse_video_id(url)),
        title=info.get("title", ""),
        description=info.get("description", ""),
        channel_name=info.get("channel", "") or info.get("uploader", ""),
        channel_url=info.get("channel_url", "") or info.get("uploader_url", ""),
        upload_date=_format_upload_date(info.get("upload_date")),
        duration_seconds=duration,
        duration_formatted=_format_duration(duration),
        view_count=info.get("view_count", 0) or 0,
        like_count=info.get("like_count"),
        tags=info.get("tags") or [],
        categories=info.get("categories") or [],
        thumbnail_url=info.get("thumbnail", ""),
        webpage_url=info.get("webpage_url", url),
        chapters=_extract_chapters(info),
    )
