from __future__ import annotations

import pytest

from agent_learner.ingest.youtube_metadata import (
    VideoMetadata,
    parse_video_id,
    _format_duration,
    _format_upload_date,
)
from agent_learner.ingest.youtube_transcript import (
    TranscriptResult,
    TranscriptSegment,
    _format_timestamp,
    format_transcript_with_timestamps,
)
from agent_learner.sources import detect_source_type, SourceType
from agent_learner.output import (
    format_knowledge_card,
    format_as_rules,
    format_as_memory,
    format_raw_content,
    slugify,
)
from agent_learner.distill import DistilledKnowledge


class TestParseVideoId:
    def test_standard_url(self):
        assert parse_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    def test_short_url(self):
        assert parse_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    def test_embed_url(self):
        assert parse_video_id("https://www.youtube.com/embed/dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    def test_shorts_url(self):
        assert parse_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    def test_bare_id(self):
        assert parse_video_id("dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    def test_url_with_extra_params(self):
        assert parse_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30") == "dQw4w9WgXcQ"

    def test_invalid_url_raises(self):
        with pytest.raises(ValueError):
            parse_video_id("https://example.com/notavideo")


class TestFormatDuration:
    def test_seconds_only(self):
        assert _format_duration(45) == "00:00:45"

    def test_minutes_and_seconds(self):
        assert _format_duration(125) == "00:02:05"

    def test_hours(self):
        assert _format_duration(3661) == "01:01:01"

    def test_zero(self):
        assert _format_duration(0) == "00:00:00"


class TestFormatUploadDate:
    def test_valid_date(self):
        assert _format_upload_date("20231225") == "2023-12-25"

    def test_none(self):
        assert _format_upload_date(None) == ""

    def test_short_string(self):
        assert _format_upload_date("2023") == ""


class TestFormatTimestamp:
    def test_under_minute(self):
        assert _format_timestamp(45.0) == "00:45"

    def test_minutes(self):
        assert _format_timestamp(125.0) == "02:05"

    def test_hours(self):
        assert _format_timestamp(3661.0) == "01:01:01"


class TestFormatTranscriptWithTimestamps:
    def test_with_segments(self):
        result = TranscriptResult(
            segments=[
                TranscriptSegment(text="Hello world", start=0.0, duration=2.0),
                TranscriptSegment(text="Testing", start=65.0, duration=1.5),
            ],
            language="en",
            is_generated=False,
            full_text="Hello world Testing",
        )
        formatted = format_transcript_with_timestamps(result)
        assert "[00:00] Hello world" in formatted
        assert "[01:05] Testing" in formatted

    def test_empty_segments(self):
        result = TranscriptResult(full_text="[No transcript available]")
        assert format_transcript_with_timestamps(result) == "[No transcript available]"


class TestDetectSourceType:
    def test_youtube_watch(self):
        assert detect_source_type("https://www.youtube.com/watch?v=abc") == SourceType.YOUTUBE

    def test_youtube_short(self):
        assert detect_source_type("https://youtu.be/abc") == SourceType.YOUTUBE

    def test_web_url(self):
        assert detect_source_type("https://example.com/article") == SourceType.WEB

    def test_local_file(self):
        assert detect_source_type("/tmp/notes.txt") == SourceType.FILE


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello World") == "hello-world"

    def test_special_chars(self):
        assert slugify("Test: A/B (draft)") == "test-ab-draft"


class TestOutputFormats:
    @pytest.fixture()
    def sample_knowledge(self):
        return DistilledKnowledge(
            title="Test Knowledge",
            source_url="https://example.com",
            source_type="web",
            summary="A test summary of knowledge.",
            principles=["Always test first", "Never skip reviews"],
            patterns=["Red/Green/Refactor cycle"],
            anti_patterns=["Vibe coding without review"],
            key_quotes=["Code is read more than written"],
            tools_mentioned=["pytest", "Docker"],
            applicable_contexts=["testing", "code review"],
        )

    def test_knowledge_card(self, sample_knowledge):
        output = format_knowledge_card(sample_knowledge)
        assert "# Test Knowledge" in output
        assert "## Summary" in output
        assert "A test summary" in output
        assert "## Principles" in output
        assert "Always test first" in output
        assert "## Anti-Patterns" in output
        assert "Vibe coding" in output
        assert "## Key Quotes" in output
        assert "pytest, Docker" in output

    def test_rules_format(self, sample_knowledge):
        output = format_as_rules(sample_knowledge)
        assert "## Learned: Test Knowledge" in output
        assert "- Always test first" in output
        assert "- DO NOT: Vibe coding without review" in output

    def test_memory_format(self, sample_knowledge):
        output = format_as_memory(sample_knowledge)
        assert "---" in output
        assert "type: reference" in output
        assert "## Key Principles" in output
        assert "Always test first" in output
        assert "## Anti-Patterns" in output

    def test_raw_content(self):
        output = format_raw_content(
            title="Raw Test",
            source_url="https://example.com",
            source_type="web",
            content="Some raw content here.",
        )
        assert "# Raw Test" in output
        assert "## Content" in output
        assert "Some raw content here." in output
