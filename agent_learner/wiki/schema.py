from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import frontmatter

REQUIRED_FRONTMATTER_KEYS: tuple[str, ...] = (
    "name",
    "type",
    "created",
    "updated",
    "sources",
)

VALID_PAGE_TYPES: tuple[str, ...] = (
    "concept",
    "entity",
    "source",
    "strategy",
    "context",
    "index",
    "log",
)


@dataclass
class Page:
    path: Path
    frontmatter: dict = field(default_factory=dict)
    body: str = ""


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def read_page(path: Path) -> Page:
    """Load a markdown page and its YAML frontmatter from disk."""
    path = Path(path)
    post = frontmatter.loads(path.read_text(encoding="utf-8"))
    meta = dict(post.metadata)
    return Page(path=path, frontmatter=meta, body=post.content)


def write_page(page: Page) -> None:
    """Write a :class:`Page` to disk.

    Bumps ``updated`` to the current UTC time and verifies that all
    required frontmatter keys are present before writing.
    """
    meta = dict(page.frontmatter)
    meta["updated"] = _now_iso()

    missing = [k for k in REQUIRED_FRONTMATTER_KEYS if k not in meta]
    if missing:
        raise ValueError(
            f"Page {page.path} missing required frontmatter keys: {missing}"
        )

    post = frontmatter.Post(page.body, **meta)
    page.path.parent.mkdir(parents=True, exist_ok=True)
    page.path.write_text(frontmatter.dumps(post) + "\n", encoding="utf-8")
    page.frontmatter = meta
