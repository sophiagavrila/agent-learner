"""Tests for single-source wiki ingest (ISC-13..ISC-18 + ISC-14 frontmatter + ISC-22).

Scenario: init a fresh wiki, stage `test_source_a.md` outside `raw/`, monkey-patch
`agent_learner.wiki.ingest._extract` with a deterministic fake, then call
`ingest_source(...)` and verify the 7-step pipeline's observable side effects.

No live LLM calls. No network. The monkey-patch is applied by dotted string path
per the contract so the Implementer's module-local reference is redirected.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from unittest.mock import MagicMock

import frontmatter
import pytest

from agent_learner.wiki import (
    ExtractedFacts,
    ingest_source,
    init_wiki,
    slugify,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "sources"
REQUIRED_FM_KEYS = {"name", "type", "created", "updated", "sources"}


def _fake_extract_a_impl(raw_text: str, *, source_id: str) -> ExtractedFacts:
    """Deterministic fake extractor for source A. Matches contract example."""
    return ExtractedFacts(
        summary="A summary",
        entities=["EntityX"],
        concepts=["ConceptY"],
        claims=["Claim A1"],
    )


@pytest.fixture
def fake_extract_a(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """MagicMock wrapping the A-extractor, pre-patched onto the ingest
    module. Tests that take this fixture get the mock installed automatically."""
    mock = MagicMock(wraps=_fake_extract_a_impl)
    monkeypatch.setattr("agent_learner.wiki.ingest._extract", mock)
    return mock


@pytest.fixture
def staged_source_a(tmp_path: Path) -> Path:
    """Copy test_source_a.md into a staging dir OUTSIDE the wiki root.

    This exercises the ingest pipeline's Step 1 (Read/copy) — the fixture
    is intentionally NOT placed directly in `raw/`.
    """
    staging = tmp_path / "_staging"
    staging.mkdir()
    dst = staging / "test_source_a.md"
    shutil.copy(FIXTURE_DIR / "test_source_a.md", dst)
    return dst


@pytest.fixture
def wiki_root(tmp_path: Path) -> Path:
    """A separate tmp subdir so staging and wiki live side-by-side."""
    root = tmp_path / "wiki_root"
    root.mkdir()
    init_wiki(root)
    return root


class TestIngestSourceSideEffects:
    """ISC-13..ISC-18 + ISC-22: single source A ingest."""

    def test_raw_receives_exactly_one_copied_source(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        ingest_source(staged_source_a, wiki_root=wiki_root)

        raw_files = sorted((wiki_root / "raw").iterdir())
        assert len(raw_files) == 1, f"expected 1 raw file, got {raw_files}"
        assert raw_files[0].name == "test-source-a.md"

    def test_source_page_is_created_with_slugified_name(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        ingest_source(staged_source_a, wiki_root=wiki_root)

        source_pages = sorted((wiki_root / "wiki" / "sources").glob("*.md"))
        assert len(source_pages) == 1
        assert source_pages[0].name == "test-source-a.md"

    def test_source_page_has_required_frontmatter(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        """ISC-14: every page must carry all 5 required frontmatter keys."""
        ingest_source(staged_source_a, wiki_root=wiki_root)

        source_page = wiki_root / "wiki" / "sources" / "test-source-a.md"
        post = frontmatter.load(source_page)
        fm = post.metadata

        missing = REQUIRED_FM_KEYS - set(fm.keys())
        assert not missing, f"source page missing frontmatter keys: {missing}"

        assert fm["type"] == "source"
        assert isinstance(fm["sources"], list)
        assert "test-source-a" in fm["sources"]
        assert fm["name"]  # non-empty
        assert fm["created"]
        assert fm["updated"]

    def test_entity_and_concept_pages_are_created(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        ingest_source(staged_source_a, wiki_root=wiki_root)

        entity_pages = list((wiki_root / "wiki" / "entities").glob("*.md"))
        concept_pages = list((wiki_root / "wiki" / "concepts").glob("*.md"))

        assert len(entity_pages) >= 1, "expected at least one entity page (EntityX)"
        assert len(concept_pages) >= 1, "expected at least one concept page (ConceptY)"

        entity_slug = slugify("EntityX")
        concept_slug = slugify("ConceptY")
        assert (wiki_root / "wiki" / "entities" / f"{entity_slug}.md").exists()
        assert (wiki_root / "wiki" / "concepts" / f"{concept_slug}.md").exists()

    def test_index_grew_with_source_link(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        """ISC-22: INDEX.md must gain at least one line referencing the source slug."""
        index_path = wiki_root / "wiki" / "INDEX.md"
        before_lines = index_path.read_text().splitlines()

        ingest_source(staged_source_a, wiki_root=wiki_root)

        after_text = index_path.read_text()
        after_lines = after_text.splitlines()

        assert len(after_lines) > len(before_lines), (
            "INDEX.md did not grow after ingest"
        )
        assert "[[test-source-a]]" in after_text, (
            "INDEX.md missing [[test-source-a]] link"
        )

    def test_index_link_lands_under_sources_section(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        """Regression: source links must appear under ## Sources, not under
        the last section of INDEX.md. Caught during QA Gate 4."""
        ingest_source(staged_source_a, wiki_root=wiki_root)

        text = (wiki_root / "wiki" / "INDEX.md").read_text()
        lines = text.splitlines()

        try:
            sources_idx = next(
                i for i, row in enumerate(lines) if row.strip() == "## Sources"
            )
        except StopIteration:
            raise AssertionError("INDEX.md missing '## Sources' heading")

        next_heading_idx = len(lines)
        for i in range(sources_idx + 1, len(lines)):
            if lines[i].startswith("## "):
                next_heading_idx = i
                break

        section_body = "\n".join(lines[sources_idx + 1 : next_heading_idx])
        assert "[[test-source-a]]" in section_body, (
            "source link did not land under '## Sources' section — "
            f"INDEX.md contents:\n{text}"
        )

    def test_log_line_matches_required_format(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        """LOG.md must contain one structured line per ingest call."""
        ingest_source(staged_source_a, wiki_root=wiki_root)

        log_text = (wiki_root / "wiki" / "LOG.md").read_text()
        lines = [line for line in log_text.splitlines() if line.strip()]
        assert len(lines) == 1, f"expected exactly 1 log line, got {len(lines)}: {lines}"

        pattern = re.compile(
            r"^\[.*Z\] INGEST source=test-source-a touched=\[.*\] created=\[.*\] contradictions=0$"
        )
        assert pattern.match(lines[0]), (
            f"log line did not match expected format: {lines[0]!r}"
        )

    def test_extract_was_called(
        self,
        wiki_root: Path,
        staged_source_a: Path,
        fake_extract_a: MagicMock,
    ) -> None:
        """Sanity: the mocked extractor was actually invoked. Guards against
        a test that silently bypasses Step 2 of the pipeline."""
        ingest_source(staged_source_a, wiki_root=wiki_root)

        assert fake_extract_a.call_count >= 1, (
            "_extract was never called — pipeline Step 2 was skipped"
        )
