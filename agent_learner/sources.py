from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class SourceType(Enum):
    YOUTUBE = "youtube"
    WEB = "web"
    FILE = "file"


@dataclass
class IngestedContent:
    title: str
    source_url: str
    source_type: SourceType
    content: str
    metadata_block: str


_YOUTUBE_PATTERNS = [
    re.compile(r"(?:youtube\.com|youtu\.be)/"),
    re.compile(r"^[a-zA-Z0-9_-]{11}$"),
]


def detect_source_type(source: str) -> SourceType:
    for pattern in _YOUTUBE_PATTERNS:
        if pattern.search(source):
            return SourceType.YOUTUBE
    if source.startswith(("http://", "https://")):
        return SourceType.WEB
    return SourceType.FILE


def ingest(source: str) -> IngestedContent:
    source_type = detect_source_type(source)

    if source_type == SourceType.YOUTUBE:
        return _ingest_youtube(source)
    elif source_type == SourceType.WEB:
        return _ingest_web(source)
    else:
        return _ingest_file(source)


def _ingest_youtube(url: str) -> IngestedContent:
    from agent_learner.ingest.youtube_metadata import extract_metadata, parse_video_id
    from agent_learner.ingest.youtube_transcript import (
        extract_transcript,
        format_transcript_with_timestamps,
    )

    video_id = parse_video_id(url)
    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    metadata = extract_metadata(canonical_url)
    transcript = extract_transcript(video_id)

    timestamped = format_transcript_with_timestamps(transcript)

    metadata_block = (
        f"- Channel: {metadata.channel_name}\n"
        f"- Published: {metadata.upload_date}\n"
        f"- Duration: {metadata.duration_formatted}\n"
        f"- Views: {metadata.view_count:,}\n"
    )

    chapters_text = ""
    if metadata.chapters:
        chapter_lines = []
        for ch in metadata.chapters:
            start = int(ch.get("start_time", 0))
            h, rem = divmod(start, 3600)
            m, s = divmod(rem, 60)
            chapter_lines.append(f"[{h:02d}:{m:02d}:{s:02d}] {ch.get('title', '')}")
        chapters_text = "\n\nChapters:\n" + "\n".join(chapter_lines)

    content = (
        f"Description:\n{metadata.description}\n"
        f"{chapters_text}\n\n"
        f"Transcript:\n{timestamped}\n\n"
        f"Raw transcript:\n{transcript.full_text}"
    )

    return IngestedContent(
        title=metadata.title,
        source_url=canonical_url,
        source_type=SourceType.YOUTUBE,
        content=content,
        metadata_block=metadata_block,
    )


def _ingest_web(url: str) -> IngestedContent:
    from agent_learner.ingest.web import extract_web_content

    web = extract_web_content(url)

    metadata_block = (
        f"- Author: {web.author or 'Unknown'}\n"
        f"- Published: {web.date or 'Unknown'}\n"
        f"- Domain: {web.source_domain}\n"
    )

    return IngestedContent(
        title=web.title or url,
        source_url=url,
        source_type=SourceType.WEB,
        content=web.text,
        metadata_block=metadata_block,
    )


def _ingest_file(path: str) -> IngestedContent:
    import os

    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, encoding="utf-8") as f:
        content = f.read()

    filename = os.path.basename(path)

    return IngestedContent(
        title=filename,
        source_url=f"file://{os.path.abspath(path)}",
        source_type=SourceType.FILE,
        content=content,
        metadata_block=f"- File: {path}\n- Size: {len(content):,} chars\n",
    )
