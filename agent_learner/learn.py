from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from agent_learner.distill import (
    DistilledKnowledge,
    distill,
    distill_heuristically,
)
from agent_learner.output import format_raw_content
from agent_learner.sources import IngestedContent, SourceType, detect_source_type, ingest
from agent_learner.wiki.ingest import (
    _SlugCache,
    _append_line,
    _insert_under_heading,
    _upsert_reference,
)
from agent_learner.wiki.layout import WikiPaths, init_wiki
from agent_learner.wiki.schema import Page, _now_iso, write_page
from agent_learner.wiki.slug import slugify


@dataclass(frozen=True)
class LearnPaths:
    store: str
    raw: str
    source_page: str
    context_pack: str
    latest_context: str


@dataclass(frozen=True)
class LearnResult:
    source_id: str
    title: str
    source_url: str
    source_type: str
    distillation_method: str
    git_backed_store: bool
    paths: LearnPaths
    summary: str
    concepts: list[str]
    principles: list[str]
    patterns: list[str]
    anti_patterns: list[str]

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True)


@dataclass(frozen=True)
class RecallResult:
    query: str
    matches: list[str]
    store: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True)


def default_store() -> Path:
    return Path(os.environ.get("AGENT_LEARNER_HOME", "~/.agent-learner")).expanduser()


def is_git_backed(path: Path) -> bool:
    for parent in (path, *path.parents):
        if (parent / ".git").exists():
            return True
    return False


def _normalize_web_url(url: str) -> str:
    parsed = urlparse(url)
    query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    return urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path.rstrip("/") or "/",
        "",
        query,
        "",
    ))


def _stable_source_id(source: str, ingested: IngestedContent) -> str:
    if ingested.source_type == SourceType.YOUTUBE:
        from agent_learner.ingest.youtube_metadata import parse_video_id

        return f"youtube-{parse_video_id(ingested.source_url)}"

    if ingested.source_type == SourceType.WEB:
        normalized = _normalize_web_url(ingested.source_url)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:10]
        domain = urlparse(normalized).netloc or "web"
        return slugify(f"web {domain} {digest}")

    digest = hashlib.sha256(ingested.content.encode("utf-8")).hexdigest()[:10]
    return slugify(f"file {Path(source).stem} {digest}")


def _has_model_access() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or shutil.which("claude"))


def distill_with_fallback(
    *,
    title: str,
    content: str,
    source_url: str,
    source_type: str,
    allow_ai: bool = True,
) -> tuple[DistilledKnowledge, str]:
    if allow_ai and _has_model_access():
        return (
            distill(
                title=title,
                content=content,
                source_url=source_url,
                source_type=source_type,
            ),
            "claude",
        )

    return (
        distill_heuristically(
            title=title,
            content=content,
            source_url=source_url,
            source_type=source_type,
        ),
        "heuristic",
    )


def _render_lines(title: str, items: list[str]) -> list[str]:
    lines = [f"## {title}", ""]
    if items:
        lines.extend(f"- {item}" for item in items)
    else:
        lines.append("_None captured._")
    lines.append("")
    return lines


def _render_context_pack(
    *,
    knowledge: DistilledKnowledge,
    source_id: str,
    raw_path: Path,
    source_page_path: Path,
    distillation_method: str,
) -> str:
    lines = [
        f"# Agent context: {knowledge.title}",
        "",
        f"- Source ID: `{source_id}`",
        f"- Source: {knowledge.source_url}",
        f"- Type: {knowledge.source_type}",
        f"- Distillation: {distillation_method}",
        f"- Source page: `{source_page_path}`",
        f"- Raw transcript/content: `{raw_path}`",
        "",
        "## What Copilot should know",
        "",
        knowledge.summary or "_No summary captured._",
        "",
    ]
    lines.extend(_render_lines("Concepts and contexts", knowledge.applicable_contexts))
    lines.extend(_render_lines("Tools and entities", knowledge.tools_mentioned))
    lines.extend(_render_lines("Principles", knowledge.principles))
    lines.extend(_render_lines("Patterns", knowledge.patterns))
    lines.extend(_render_lines("Anti-patterns", knowledge.anti_patterns))
    if knowledge.key_quotes:
        lines.extend(_render_lines("Key quotes", knowledge.key_quotes))
    lines.extend([
        "## Full-detail access",
        "",
        "Use the raw transcript/content path for exact wording and the source page for cross-linked concepts.",
        "",
    ])
    return "\n".join(lines)


def _render_source_body(
    *,
    knowledge: DistilledKnowledge,
    context_slugs: list[str],
    entity_slugs: list[str],
    raw_path: Path,
    context_path: Path,
    distillation_method: str,
) -> str:
    lines = [
        f"# {knowledge.title}",
        "",
        knowledge.summary or "_No summary captured._",
        "",
        "## Provenance",
        "",
        f"- Source: {knowledge.source_url}",
        f"- Type: {knowledge.source_type}",
        f"- Distillation: {distillation_method}",
        f"- Raw transcript/content: `{raw_path}`",
        f"- Agent context pack: `{context_path}`",
        "",
    ]
    lines.extend(_render_lines("Concepts", [f"[[{slug}]]" for slug in context_slugs]))
    lines.extend(_render_lines("Entities", [f"[[{slug}]]" for slug in entity_slugs]))
    lines.extend(_render_lines("Principles", knowledge.principles))
    lines.extend(_render_lines("Patterns", knowledge.patterns))
    lines.extend(_render_lines("Anti-patterns", knowledge.anti_patterns))
    return "\n".join(lines)


def learn_source(
    source: str,
    *,
    store: str | Path | None = None,
    allow_ai: bool = True,
) -> LearnResult:
    store_path = Path(store).expanduser() if store is not None else default_store()
    paths: WikiPaths = init_wiki(store_path)

    ingested = ingest(source)
    source_id = _stable_source_id(source, ingested)
    raw_path = paths.raw / f"{source_id}.md"
    source_page_path = paths.sources / f"{source_id}.md"
    context_path = paths.context / f"{source_id}.md"
    latest_context_path = store_path / "LATEST.md"

    raw_text = format_raw_content(
        title=ingested.title,
        source_url=ingested.source_url,
        source_type=ingested.source_type.value,
        content=ingested.content,
    )
    raw_path.write_text(raw_text, encoding="utf-8")

    knowledge, distillation_method = distill_with_fallback(
        title=ingested.title,
        content=ingested.content,
        source_url=ingested.source_url,
        source_type=ingested.source_type.value,
        allow_ai=allow_ai,
    )

    concept_cache = _SlugCache(paths.concepts)
    entity_cache = _SlugCache(paths.entities)
    concept_slugs: list[str] = []
    entity_slugs: list[str] = []
    created: list[str] = []
    updated: list[str] = []

    for concept in knowledge.applicable_contexts:
        slug, path, was_created = _upsert_reference(
            cache=concept_cache,
            name=concept,
            page_type="concept",
            source_id=source_id,
        )
        concept_slugs.append(slug)
        (created if was_created else updated).append(path.stem)

    for entity in knowledge.tools_mentioned:
        slug, path, was_created = _upsert_reference(
            cache=entity_cache,
            name=entity,
            page_type="entity",
            source_id=source_id,
        )
        entity_slugs.append(slug)
        (created if was_created else updated).append(path.stem)

    context_text = _render_context_pack(
        knowledge=knowledge,
        source_id=source_id,
        raw_path=raw_path,
        source_page_path=source_page_path,
        distillation_method=distillation_method,
    )
    now = _now_iso()
    context_page = Page(
        path=context_path,
        frontmatter={
            "name": f"Agent context: {knowledge.title}",
            "type": "context",
            "created": now,
            "updated": now,
            "sources": [source_id],
            "source_id": source_id,
            "source_url": ingested.source_url,
            "source_type": ingested.source_type.value,
            "distillation": distillation_method,
        },
        body=context_text,
    )
    write_page(context_page)
    latest_context_path.write_text(
        context_path.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    source_page = Page(
        path=source_page_path,
        frontmatter={
            "name": knowledge.title,
            "type": "source",
            "created": now,
            "updated": now,
            "sources": [source_id],
            "source_id": source_id,
            "source_url": ingested.source_url,
            "source_type": ingested.source_type.value,
            "distillation": distillation_method,
            "raw_path": str(raw_path),
            "context_path": str(context_path),
        },
        body=_render_source_body(
            knowledge=knowledge,
            context_slugs=concept_slugs,
            entity_slugs=entity_slugs,
            raw_path=raw_path,
            context_path=context_path,
            distillation_method=distillation_method,
        ),
    )
    write_page(source_page)

    index_line = f"- [[{source_id}]] — {knowledge.title} ({now})"
    index_text = paths.index.read_text(encoding="utf-8")
    if f"[[{source_id}]]" not in index_text:
        _insert_under_heading(paths.index, "Sources", index_line)

    log_line = (
        f"[{now}] LEARN source={source_id} type={ingested.source_type.value} "
        f"distillation={distillation_method} touched=[{','.join(updated)}] "
        f"created=[{','.join(created)}]"
    )
    _append_line(paths.log, log_line)

    return LearnResult(
        source_id=source_id,
        title=knowledge.title,
        source_url=ingested.source_url,
        source_type=ingested.source_type.value,
        distillation_method=distillation_method,
        git_backed_store=is_git_backed(store_path),
        paths=LearnPaths(
            store=str(store_path),
            raw=str(raw_path),
            source_page=str(source_page_path),
            context_pack=str(context_path),
            latest_context=str(latest_context_path),
        ),
        summary=knowledge.summary,
        concepts=knowledge.applicable_contexts,
        principles=knowledge.principles,
        patterns=knowledge.patterns,
        anti_patterns=knowledge.anti_patterns,
    )


def _score_context(text: str, query: str) -> int:
    terms = [term.lower() for term in query.split() if term.strip()]
    lower = text.lower()
    return sum(lower.count(term) for term in terms)


def recall_context(
    query: str = "",
    *,
    store: str | Path | None = None,
    limit: int = 3,
) -> RecallResult:
    store_path = Path(store).expanduser() if store is not None else default_store()
    context_dir = WikiPaths.from_root(store_path).context
    if not context_dir.exists():
        return RecallResult(query=query, matches=[], store=str(store_path))

    candidates = sorted(
        context_dir.glob("*.md"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    if query:
        scored = [
            (_score_context(path.read_text(encoding="utf-8"), query), path)
            for path in candidates
        ]
        candidates = [
            path for score, path in sorted(
                scored,
                key=lambda item: (item[0], item[1].stat().st_mtime),
                reverse=True,
            )
            if score > 0
        ]

    matches = [
        path.read_text(encoding="utf-8")
        for path in candidates[:limit]
    ]
    return RecallResult(query=query, matches=matches, store=str(store_path))


def detect_prompt_source(prompt: str) -> SourceType | None:
    if "http://" not in prompt and "https://" not in prompt:
        return None
    return detect_source_type(prompt)
