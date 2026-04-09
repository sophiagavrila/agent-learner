from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from agent_learner.wiki.layout import WikiPaths, init_wiki
from agent_learner.wiki.schema import Page, _now_iso, read_page, write_page
from agent_learner.wiki.slug import slugify


@dataclass
class ExtractedFacts:
    summary: str
    entities: list[str] = field(default_factory=list)
    concepts: list[str] = field(default_factory=list)
    claims: list[str] = field(default_factory=list)


@dataclass
class IngestResult:
    source_id: str
    source_page: Path
    created: list[Path] = field(default_factory=list)
    updated: list[Path] = field(default_factory=list)
    index_line: str = ""
    log_line: str = ""


def _now_iso_z() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _extract(raw_text: str, *, source_id: str) -> ExtractedFacts:
    """Real extraction path. **Tests monkeypatch this function.**

    Calls :func:`agent_learner.distill.distill` and best-effort maps the
    result into :class:`ExtractedFacts`. Raises if no Anthropic credentials
    are configured — M1 always patches this symbol in tests.

    Field mapping is intentionally loose for M1: ``tools_mentioned`` → entities,
    ``applicable_contexts`` → concepts, ``principles`` → claims. Refine in M5.
    """
    from agent_learner.distill import distill

    knowledge = distill(
        title=source_id,
        content=raw_text,
        source_url=f"file://{source_id}",
        source_type="file",
    )
    return ExtractedFacts(
        summary=knowledge.summary,
        entities=list(knowledge.tools_mentioned),
        concepts=list(knowledge.applicable_contexts),
        claims=list(knowledge.principles),
    )


class _SlugCache:
    """Canonical name → slug map for a single reference directory.

    Scanned once per ingest call. Collapses the N+1 pattern where every
    entity/concept upsert used to re-glob the directory and re-read pages
    just to check for a name collision.
    """

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self._name_to_slug: dict[str, str] = {}
        self._slugs: set[str] = set()
        if not directory.exists():
            return
        for path in directory.glob("*.md"):
            self._slugs.add(path.stem)
            name = read_page(path).frontmatter.get("name")
            if isinstance(name, str):
                self._name_to_slug[name] = path.stem

    def lookup(self, name: str) -> str | None:
        return self._name_to_slug.get(name)

    def allocate(self, name: str) -> str:
        slug = slugify(name, existing=self._slugs)
        self._slugs.add(slug)
        self._name_to_slug[name] = slug
        return slug


def _render_link_section(title: str, slugs: Iterable[str]) -> list[str]:
    lines = [f"## {title}", ""]
    slug_list = list(slugs)
    if slug_list:
        lines.extend(f"- [[{slug}]]" for slug in slug_list)
    else:
        lines.append("_None._")
    lines.append("")
    return lines


def _render_source_body(
    summary: str,
    entity_slugs: list[str],
    concept_slugs: list[str],
) -> str:
    lines: list[str] = []
    if summary:
        lines.append(summary)
        lines.append("")
    lines.extend(_render_link_section("Entities", entity_slugs))
    lines.extend(_render_link_section("Concepts", concept_slugs))
    return "\n".join(lines)


def _new_reference_page(
    *,
    path: Path,
    name: str,
    page_type: str,
    source_id: str,
) -> Page:
    now = _now_iso()
    body = (
        f"# {name}\n\n"
        f"## From [[{source_id}]]\n\n"
        f"First seen in [[{source_id}]].\n"
    )
    return Page(
        path=path,
        frontmatter={
            "name": name,
            "type": page_type,
            "created": now,
            "updated": now,
            "sources": [source_id],
        },
        body=body,
    )


def _append_reference(page: Page, *, source_id: str) -> Page:
    page.body = (
        page.body.rstrip()
        + f"\n\n## From [[{source_id}]]\n\nAlso referenced in [[{source_id}]].\n"
    )
    sources = list(page.frontmatter.get("sources") or [])
    if source_id not in sources:
        sources.append(source_id)
    page.frontmatter["sources"] = sources
    return page


def _upsert_reference(
    *,
    cache: _SlugCache,
    name: str,
    page_type: str,
    source_id: str,
) -> tuple[str, Path, bool]:
    """Create or append a reference page keyed by canonical ``name``.

    Same canonical name → append (bidirectional cross-refs). Different
    name that slug-collides → allocate a fresh ``-2``/``-3`` slug via
    :func:`slugify`. Returns ``(slug, path, created)``.
    """
    existing_slug = cache.lookup(name)
    if existing_slug is not None:
        path = cache.directory / f"{existing_slug}.md"
        page = _append_reference(read_page(path), source_id=source_id)
        write_page(page)
        return existing_slug, path, False

    slug = cache.allocate(name)
    path = cache.directory / f"{slug}.md"
    page = _new_reference_page(
        path=path,
        name=name,
        page_type=page_type,
        source_id=source_id,
    )
    write_page(page)
    return slug, path, True


def _append_line(path: Path, line: str) -> None:
    """Strict append. Used for LOG.md where order == history."""
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _insert_under_heading(path: Path, heading: str, line: str) -> None:
    """Insert ``line`` into ``path`` directly under the ``## heading`` section.

    The line is placed at the end of the named section, immediately before the
    next ``## `` heading (or at EOF if the target section is the last one).
    If the heading does not exist in the file, the section is created at EOF
    and the line is placed under it.
    """
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = text.splitlines()
    marker = f"## {heading}"

    try:
        start = next(i for i, row in enumerate(lines) if row.strip() == marker)
    except StopIteration:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend([marker, "", line])
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return

    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("## "):
            end = i
            break

    insert_at = end
    while insert_at > start + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1

    lines.insert(insert_at, line)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ingest_source(
    source_path: str | Path,
    *,
    wiki_root: str | Path,
) -> IngestResult:
    """Run the M1 7-step ingest pipeline for a single source file."""
    source_path = Path(source_path)
    paths: WikiPaths = init_wiki(wiki_root)

    stem = source_path.stem
    source_id = slugify(stem)

    raw_text = source_path.read_text(encoding="utf-8")
    raw_target = paths.raw / f"{source_id}.md"
    raw_target.write_text(raw_text, encoding="utf-8")

    facts = _extract(raw_text, source_id=source_id)

    created: list[Path] = []
    updated: list[Path] = []
    entity_slugs: list[str] = []
    concept_slugs: list[str] = []

    for names, dir_path, page_type, out_slugs in (
        (facts.entities, paths.entities, "entity", entity_slugs),
        (facts.concepts, paths.concepts, "concept", concept_slugs),
    ):
        cache = _SlugCache(dir_path)
        for name in names:
            slug, ref_path, was_created = _upsert_reference(
                cache=cache,
                name=name,
                page_type=page_type,
                source_id=source_id,
            )
            out_slugs.append(slug)
            (created if was_created else updated).append(ref_path)

    now = _now_iso()
    source_page_path = paths.sources / f"{source_id}.md"
    source_page = Page(
        path=source_page_path,
        frontmatter={
            "name": stem,
            "type": "source",
            "created": now,
            "updated": now,
            "sources": [source_id],
        },
        body=_render_source_body(facts.summary, entity_slugs, concept_slugs),
    )
    write_page(source_page)

    # Step 5 (contradictions) intentionally stubbed — M4 lint owns it.

    index_line = f"- [[{source_id}]] — {stem} ({now})"
    _insert_under_heading(paths.index, "Sources", index_line)

    touched = ",".join(p.stem for p in updated)
    created_slugs = ",".join(p.stem for p in created)
    log_line = (
        f"[{_now_iso_z()}] INGEST source={source_id} "
        f"touched=[{touched}] created=[{created_slugs}] contradictions=0"
    )
    _append_line(paths.log, log_line)

    return IngestResult(
        source_id=source_id,
        source_page=source_page_path,
        created=created,
        updated=updated,
        index_line=index_line,
        log_line=log_line,
    )
