from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_learner.distill import DistilledKnowledge, distill_heuristically
from agent_learner.learn import learn_source, recall_context
from agent_learner.learn_cli import build_parser
from agent_learner.sources import IngestedContent, SourceType


def _fake_ingest(source: str) -> IngestedContent:
    return IngestedContent(
        title="Practical TDD Talk",
        source_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        source_type=SourceType.YOUTUBE,
        content=(
            "Description:\nA talk about practical testing.\n\n"
            "Transcript:\n[00:00] Always write the failing test first.\n"
            "[00:12] Use pytest to keep feedback loops fast.\n"
            "[00:30] Avoid testing implementation details because it makes refactors brittle."
        ),
        metadata_block="- Channel: Example\n",
    )


def _fake_distill(**kwargs: object) -> tuple[DistilledKnowledge, str]:
    return (
        DistilledKnowledge(
            title="Practical TDD Talk",
            source_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            source_type="youtube",
            summary="A practical talk about using TDD to keep feedback loops fast.",
            principles=["Always write the failing test first"],
            patterns=["Use pytest to keep feedback loops fast"],
            anti_patterns=[
                "Avoid testing implementation details because it makes refactors brittle"
            ],
            key_quotes=["Always write the failing test first"],
            tools_mentioned=["pytest"],
            applicable_contexts=["testing"],
        ),
        "heuristic",
    )


@pytest.fixture
def patched_learning(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("agent_learner.learn.ingest", _fake_ingest)
    monkeypatch.setattr("agent_learner.learn.distill_with_fallback", _fake_distill)


def test_learn_source_persists_raw_source_page_context_and_log(
    tmp_path: Path,
    patched_learning: None,
) -> None:
    result = learn_source(
        "https://youtu.be/dQw4w9WgXcQ?t=12",
        store=tmp_path,
        allow_ai=False,
    )

    assert result.source_id == "youtube-dQw4w9WgXcQ"
    assert result.distillation_method == "heuristic"
    assert not result.git_backed_store

    raw = Path(result.paths.raw)
    source_page = Path(result.paths.source_page)
    context_pack = Path(result.paths.context_pack)
    latest = Path(result.paths.latest_context)

    assert raw.exists()
    assert source_page.exists()
    assert context_pack.exists()
    assert latest.exists()

    raw_text = raw.read_text()
    assert "[00:00] Always write the failing test first" in raw_text

    context_text = context_pack.read_text()
    assert "A practical talk about using TDD" in context_text
    assert "Raw transcript/content:" in context_text
    assert "Always write the failing test first" in context_text
    assert latest.read_text() == context_text

    index_text = (tmp_path / "wiki" / "INDEX.md").read_text()
    assert "[[youtube-dQw4w9WgXcQ]]" in index_text
    log_text = (tmp_path / "wiki" / "LOG.md").read_text()
    assert "LEARN source=youtube-dQw4w9WgXcQ" in log_text


def test_recall_returns_query_matching_context(
    tmp_path: Path,
    patched_learning: None,
) -> None:
    learn_source("https://youtu.be/dQw4w9WgXcQ", store=tmp_path, allow_ai=False)

    result = recall_context("pytest", store=tmp_path, limit=1)

    assert result.query == "pytest"
    assert len(result.matches) == 1
    assert "Use pytest to keep feedback loops fast" in result.matches[0]


def test_learning_same_source_twice_keeps_one_index_entry(
    tmp_path: Path,
    patched_learning: None,
) -> None:
    learn_source("https://youtu.be/dQw4w9WgXcQ", store=tmp_path, allow_ai=False)
    learn_source("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30", store=tmp_path, allow_ai=False)

    index_text = (tmp_path / "wiki" / "INDEX.md").read_text()

    assert index_text.count("[[youtube-dQw4w9WgXcQ]]") == 1


def test_recall_json_is_machine_readable(
    tmp_path: Path,
    patched_learning: None,
) -> None:
    learn_source("https://youtu.be/dQw4w9WgXcQ", store=tmp_path, allow_ai=False)

    payload = json.loads(recall_context("testing", store=tmp_path).to_json())

    assert payload["query"] == "testing"
    assert payload["matches"]


def test_heuristic_distillation_extracts_useful_offline_rules() -> None:
    knowledge = distill_heuristically(
        title="Offline Source",
        source_url="file://offline.md",
        source_type="file",
        content=(
            "Always write the failing test first. "
            "Use pytest to keep the feedback loop short. "
            "Avoid testing implementation details because refactors become brittle."
        ),
    )

    assert "Always write the failing test first" in knowledge.principles
    assert "testing" in knowledge.applicable_contexts
    assert any("Avoid testing implementation details" in item for item in knowledge.anti_patterns)


def test_learn_cli_parser_exposes_human_friendly_commands() -> None:
    parser = build_parser()

    learn_args = parser.parse_args(["learn", "https://example.com", "--no-ai", "--json"])
    recall_args = parser.parse_args(["recall", "pytest", "--limit", "1", "--json"])

    assert learn_args.command == "learn"
    assert learn_args.no_ai
    assert learn_args.json
    assert recall_args.command == "recall"
    assert recall_args.query == "pytest"
    assert recall_args.limit == 1


def test_recall_empty_store_is_not_a_command_failure(tmp_path: Path) -> None:
    parser = build_parser()
    args = parser.parse_args(["recall", "missing", "--store", str(tmp_path)])

    assert args.func(args) == 0
