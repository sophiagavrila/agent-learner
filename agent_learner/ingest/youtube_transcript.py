from __future__ import annotations

from dataclasses import dataclass, field

from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)


@dataclass
class TranscriptSegment:
    text: str
    start: float
    duration: float


@dataclass
class TranscriptResult:
    segments: list[TranscriptSegment] = field(default_factory=list)
    language: str = ""
    is_generated: bool = False
    full_text: str = ""


def _empty_result() -> TranscriptResult:
    return TranscriptResult(
        segments=[],
        language="",
        is_generated=False,
        full_text="[No transcript available]",
    )


def _format_timestamp(seconds: float) -> str:
    total = int(seconds)
    h, remainder = divmod(total, 3600)
    m, s = divmod(remainder, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def extract_transcript(
    video_id: str,
    preferred_languages: list[str] | None = None,
) -> TranscriptResult:
    if preferred_languages is None:
        preferred_languages = ["en"]

    ytt = YouTubeTranscriptApi()

    try:
        transcript_list = ytt.list(video_id)
    except (TranscriptsDisabled, NoTranscriptFound):
        return _empty_result()

    transcript = None

    try:
        transcript = transcript_list.find_manually_created_transcript(preferred_languages)
    except NoTranscriptFound:
        pass

    if transcript is None:
        try:
            transcript = transcript_list.find_generated_transcript(preferred_languages)
        except NoTranscriptFound:
            pass

    if transcript is None:
        try:
            all_codes = [t.language_code for t in transcript_list]
            transcript = transcript_list.find_manually_created_transcript(all_codes)
        except NoTranscriptFound:
            pass

    if transcript is None:
        try:
            all_codes = [t.language_code for t in transcript_list]
            transcript = transcript_list.find_generated_transcript(all_codes)
        except NoTranscriptFound:
            return _empty_result()

    fetched = transcript.fetch()
    segments = [
        TranscriptSegment(
            text=snippet.text,
            start=snippet.start,
            duration=snippet.duration,
        )
        for snippet in fetched
    ]
    full_text = " ".join(seg.text for seg in segments)

    return TranscriptResult(
        segments=segments,
        language=transcript.language_code,
        is_generated=transcript.is_generated,
        full_text=full_text,
    )


def format_transcript_with_timestamps(result: TranscriptResult) -> str:
    if not result.segments:
        return result.full_text
    lines = [
        f"[{_format_timestamp(seg.start)}] {seg.text}"
        for seg in result.segments
    ]
    return "\n".join(lines)
