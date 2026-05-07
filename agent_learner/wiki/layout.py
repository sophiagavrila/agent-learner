from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

_TEMPLATES_DIR = Path(__file__).parent / "templates"


@dataclass(frozen=True)
class WikiPaths:
    root: Path
    raw: Path
    wiki: Path
    concepts: Path
    entities: Path
    sources: Path
    strategies: Path
    context: Path
    index: Path
    log: Path
    schema: Path

    @classmethod
    def from_root(cls, root: str | Path) -> "WikiPaths":
        root_path = Path(root)
        wiki_dir = root_path / "wiki"
        return cls(
            root=root_path,
            raw=root_path / "raw",
            wiki=wiki_dir,
            concepts=wiki_dir / "concepts",
            entities=wiki_dir / "entities",
            sources=wiki_dir / "sources",
            strategies=wiki_dir / "strategies",
            context=wiki_dir / "context",
            index=wiki_dir / "INDEX.md",
            log=wiki_dir / "LOG.md",
            schema=root_path / "CLAUDE.md",
        )


def init_wiki(root: str | Path) -> WikiPaths:
    """Create the wiki directory scaffold.

    Idempotent: existing ``CLAUDE.md``, ``INDEX.md``, ``LOG.md`` files are
    left untouched. Missing directories and template files are created.

    Returns the resolved :class:`WikiPaths`.
    """
    paths = WikiPaths.from_root(root)

    for directory in (
        paths.root,
        paths.raw,
        paths.wiki,
        paths.concepts,
        paths.entities,
        paths.sources,
        paths.strategies,
        paths.context,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    if not paths.schema.exists():
        shutil.copyfile(_TEMPLATES_DIR / "CLAUDE.md", paths.schema)

    if not paths.index.exists():
        shutil.copyfile(_TEMPLATES_DIR / "INDEX.md", paths.index)

    if not paths.log.exists():
        paths.log.write_text("", encoding="utf-8")

    return paths
