"""Tests for wiki scaffolding (ISC-1..ISC-9).

Covers `init_wiki` directory creation, starter file population, and
idempotency guarantees from the M1 interface contract. Tests build a
fresh wiki root under `tmp_path` for isolation — no checked-in seed.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from agent_learner.wiki import WikiPaths, init_wiki


def _sha256(path: Path) -> str:
    """Content hash — used instead of mtime to dodge filesystem race flakiness."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestInitWikiDirectories:
    """ISC-1..ISC-5: directory scaffolding."""

    def test_returns_wiki_paths_instance(self, tmp_path: Path) -> None:
        paths = init_wiki(tmp_path)
        assert isinstance(paths, WikiPaths)
        assert paths.root == tmp_path

    @pytest.mark.parametrize(
        "subdir",
        [
            "raw",
            "wiki/concepts",
            "wiki/entities",
            "wiki/sources",
            "wiki/strategies",
        ],
    )
    def test_creates_directory(self, tmp_path: Path, subdir: str) -> None:
        init_wiki(tmp_path)
        assert (tmp_path / subdir).is_dir()

    def test_wiki_paths_subdirs_resolve(self, tmp_path: Path) -> None:
        """The returned WikiPaths object must point at the actually-created dirs."""
        paths = init_wiki(tmp_path)
        assert paths.raw.is_dir()
        assert paths.concepts.is_dir()
        assert paths.entities.is_dir()
        assert paths.sources.is_dir()
        assert paths.strategies.is_dir()


class TestInitWikiStarterFiles:
    """ISC-6..ISC-8: starter files populated from templates."""

    def test_claude_md_exists_with_content(self, tmp_path: Path) -> None:
        init_wiki(tmp_path)
        schema = tmp_path / "CLAUDE.md"
        assert schema.exists()
        assert schema.stat().st_size > 0
        assert schema.read_text().strip() != ""

    def test_index_md_exists_with_content(self, tmp_path: Path) -> None:
        init_wiki(tmp_path)
        index = tmp_path / "wiki" / "INDEX.md"
        assert index.exists()
        assert index.stat().st_size > 0
        assert index.read_text().strip() != ""

    def test_log_md_exists(self, tmp_path: Path) -> None:
        """LOG.md must exist after init. Empty is allowed per contract."""
        init_wiki(tmp_path)
        log = tmp_path / "wiki" / "LOG.md"
        assert log.exists()

    def test_wiki_paths_points_at_starter_files(self, tmp_path: Path) -> None:
        paths = init_wiki(tmp_path)
        assert paths.schema.exists()
        assert paths.index.exists()
        assert paths.log.exists()


class TestInitWikiIdempotency:
    """ISC-9: calling init_wiki twice must not clobber starter files."""

    def test_second_init_does_not_raise(self, tmp_path: Path) -> None:
        init_wiki(tmp_path)
        # No exception expected on re-init.
        init_wiki(tmp_path)

    def test_second_init_preserves_claude_md_contents(self, tmp_path: Path) -> None:
        init_wiki(tmp_path)
        schema = tmp_path / "CLAUDE.md"
        # Stamp the file so we can detect whether init overwrote it.
        marker = "# USER EDITED MARKER\n" + schema.read_text()
        schema.write_text(marker)
        before = _sha256(schema)

        init_wiki(tmp_path)

        after = _sha256(schema)
        assert before == after, "init_wiki must not overwrite user-edited CLAUDE.md"
        assert "USER EDITED MARKER" in schema.read_text()

    def test_second_init_preserves_index_md_contents(self, tmp_path: Path) -> None:
        init_wiki(tmp_path)
        index = tmp_path / "wiki" / "INDEX.md"
        marker = index.read_text() + "\n- [[user-added-link]]\n"
        index.write_text(marker)
        before = _sha256(index)

        init_wiki(tmp_path)

        after = _sha256(index)
        assert before == after, "init_wiki must not overwrite existing INDEX.md"
        assert "user-added-link" in index.read_text()

    def test_second_init_preserves_log_md_contents(self, tmp_path: Path) -> None:
        init_wiki(tmp_path)
        log = tmp_path / "wiki" / "LOG.md"
        log.write_text("[2026-01-01T00:00:00Z] INGEST source=seed touched=[] created=[] contradictions=0\n")
        before = _sha256(log)

        init_wiki(tmp_path)

        after = _sha256(log)
        assert before == after, "init_wiki must not truncate LOG.md"
