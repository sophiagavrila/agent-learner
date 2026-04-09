"""Tests for multi-source wiki cross-referencing (ISC-19..ISC-21 + ISC-23 / AC-2).

Scenario: init a fresh wiki, ingest source A then source B, where both sources
share a concept (`ConceptY`). The concept page must end up with backlinks to
BOTH source pages, and each source page must link to ConceptY — proving the
bidirectional reference graph is built correctly.

The `_extract` mock is a dispatcher: it inspects `source_id` to return either
the A facts or the B facts. No live LLM calls. No network.
"""

from __future__ import annotations

import datetime as _dt
import shutil
from pathlib import Path

import frontmatter
import pytest

from agent_learner.wiki import (
    ExtractedFacts,
    ingest_source,
    init_wiki,
    slugify,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "sources"


def _fake_extract_dispatcher(raw_text: str, *, source_id: str) -> ExtractedFacts:
    """Deterministic dispatcher: routes by source_id to A or B facts."""
    if "source_a" in source_id or "source-a" in source_id:
        return ExtractedFacts(
            summary="A summary",
            entities=["EntityX"],
            concepts=["ConceptY"],
            claims=["Claim A1"],
        )
    if "source_b" in source_id or "source-b" in source_id:
        return ExtractedFacts(
            summary="B summary",
            entities=["EntityZ"],
            concepts=["ConceptY"],
            claims=["Claim B1"],
        )
    raise AssertionError(f"unexpected source_id {source_id!r}")


@pytest.fixture(autouse=True)
def _patch_extract(monkeypatch: pytest.MonkeyPatch) -> None:
    """Install the dispatcher on every test in this module so individual
    tests don't each repeat the monkey-patch boilerplate."""
    monkeypatch.setattr(
        "agent_learner.wiki.ingest._extract", _fake_extract_dispatcher
    )


@pytest.fixture
def wiki_root(tmp_path: Path) -> Path:
    root = tmp_path / "wiki_root"
    root.mkdir()
    init_wiki(root)
    return root


@pytest.fixture
def staged_sources(tmp_path: Path) -> tuple[Path, Path]:
    staging = tmp_path / "_staging"
    staging.mkdir()
    a = staging / "test_source_a.md"
    b = staging / "test_source_b.md"
    shutil.copy(FIXTURE_DIR / "test_source_a.md", a)
    shutil.copy(FIXTURE_DIR / "test_source_b.md", b)
    return a, b


class TestCrossReference:
    """ISC-19..ISC-21 + ISC-23: shared concept across two sources."""

    def test_two_source_pages_exist_after_both_ingests(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        source_pages = sorted((wiki_root / "wiki" / "sources").glob("*.md"))
        assert len(source_pages) == 2, (
            f"expected 2 source pages, got {[p.name for p in source_pages]}"
        )
        names = {p.name for p in source_pages}
        assert names == {"test-source-a.md", "test-source-b.md"}

    def test_shared_concept_page_exists_once(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        concept_slug = slugify("ConceptY")
        concept_page = wiki_root / "wiki" / "concepts" / f"{concept_slug}.md"
        assert concept_page.exists(), (
            f"expected shared concept page at {concept_page}"
        )

        # And only one concept page total — ConceptY should not have been
        # duplicated under a different slug by the second ingest.
        concept_pages = list((wiki_root / "wiki" / "concepts").glob("*.md"))
        assert len(concept_pages) == 1, (
            f"expected exactly 1 concept page, got {[p.name for p in concept_pages]}"
        )

    def test_both_entities_created_distinctly(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        entity_x_slug = slugify("EntityX")
        entity_z_slug = slugify("EntityZ")
        entities_dir = wiki_root / "wiki" / "entities"

        assert (entities_dir / f"{entity_x_slug}.md").exists()
        assert (entities_dir / f"{entity_z_slug}.md").exists()

    def test_shared_concept_page_has_bidirectional_backlinks(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        """ISC-21 / AC-2: concept-y page must reference BOTH source slugs."""
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        concept_slug = slugify("ConceptY")
        concept_page = wiki_root / "wiki" / "concepts" / f"{concept_slug}.md"
        text = concept_page.read_text()

        assert "[[test-source-a]]" in text, (
            f"concept-y page missing [[test-source-a]] backlink:\n{text}"
        )
        assert "[[test-source-b]]" in text, (
            f"concept-y page missing [[test-source-b]] backlink:\n{text}"
        )

    def test_source_pages_link_to_shared_concept(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        """ISC-20: each source page must link to the shared concept slug."""
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        concept_slug = slugify("ConceptY")
        link = f"[[{concept_slug}]]"

        page_a_text = (wiki_root / "wiki" / "sources" / "test-source-a.md").read_text()
        page_b_text = (wiki_root / "wiki" / "sources" / "test-source-b.md").read_text()

        assert link in page_a_text, (
            f"source A page missing {link}:\n{page_a_text}"
        )
        assert link in page_b_text, (
            f"source B page missing {link}:\n{page_b_text}"
        )

    def test_shared_concept_frontmatter_sources_lists_both(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        concept_slug = slugify("ConceptY")
        concept_page = wiki_root / "wiki" / "concepts" / f"{concept_slug}.md"
        post = frontmatter.load(concept_page)
        sources_list = post.metadata.get("sources", [])

        assert isinstance(sources_list, list), (
            f"sources frontmatter must be a list, got {type(sources_list).__name__}"
        )
        assert "test-source-a" in sources_list, (
            f"sources list missing test-source-a: {sources_list}"
        )
        assert "test-source-b" in sources_list, (
            f"sources list missing test-source-b: {sources_list}"
        )

    def test_shared_concept_updated_timestamp_is_valid_iso(
        self,
        wiki_root: Path,
        staged_sources: tuple[Path, Path],
    ) -> None:
        """ISC-19: second ingest must have touched the concept page, so
        `updated` must be a valid ISO datetime string and >= `created`."""
        source_a, source_b = staged_sources

        ingest_source(source_a, wiki_root=wiki_root)
        ingest_source(source_b, wiki_root=wiki_root)

        concept_slug = slugify("ConceptY")
        concept_page = wiki_root / "wiki" / "concepts" / f"{concept_slug}.md"
        post = frontmatter.load(concept_page)
        fm = post.metadata

        assert "created" in fm and "updated" in fm

        # Parse both timestamps as ISO; accept both naive and Z-suffixed.
        def _parse_iso(value: object) -> _dt.datetime:
            if isinstance(value, _dt.datetime):
                return value
            s = str(value)
            if s.endswith("Z"):
                s = s[:-1] + "+00:00"
            return _dt.datetime.fromisoformat(s)

        created = _parse_iso(fm["created"])
        updated = _parse_iso(fm["updated"])

        # Normalise timezones so naive vs aware doesn't crash the comparison.
        if created.tzinfo is None and updated.tzinfo is not None:
            created = created.replace(tzinfo=updated.tzinfo)
        elif updated.tzinfo is None and created.tzinfo is not None:
            updated = updated.replace(tzinfo=created.tzinfo)

        assert updated >= created, (
            f"updated ({updated}) must be >= created ({created}) after second ingest"
        )
