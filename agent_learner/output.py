from __future__ import annotations

import re
import unicodedata
from datetime import date

from agent_learner.distill import DistilledKnowledge


def slugify(text: str) -> str:
    """Convert text to a filename-safe slug."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text).strip("-")
    return text


def _numbered_list(items: list[str]) -> str:
    return "\n".join(f"{i}. {item}" for i, item in enumerate(items, 1))


def _bulleted_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def format_knowledge_card(knowledge: DistilledKnowledge) -> str:
    """Format distilled knowledge as a structured markdown knowledge card."""
    sections: list[str] = []

    sections.append(f"# {knowledge.title}")
    sections.append("")
    sections.append(f"> Source: {knowledge.source_url} ({knowledge.source_type})")
    sections.append(f"> Distilled on: {date.today().isoformat()}")

    sections.append("")
    sections.append("## Summary")
    sections.append(knowledge.summary)

    if knowledge.principles:
        sections.append("")
        sections.append("## Principles")
        sections.append(_numbered_list(knowledge.principles))

    if knowledge.patterns:
        sections.append("")
        sections.append("## Patterns")
        sections.append(_numbered_list(knowledge.patterns))

    if knowledge.anti_patterns:
        sections.append("")
        sections.append("## Anti-Patterns")
        sections.append(_numbered_list(knowledge.anti_patterns))

    if knowledge.key_quotes:
        sections.append("")
        sections.append("## Key Quotes")
        sections.append(_bulleted_list(knowledge.key_quotes))

    if knowledge.tools_mentioned:
        sections.append("")
        sections.append("## Tools & Technologies")
        sections.append(", ".join(knowledge.tools_mentioned))

    if knowledge.applicable_contexts:
        sections.append("")
        sections.append("## When to Apply")
        sections.append(", ".join(knowledge.applicable_contexts))

    return "\n".join(sections) + "\n"


def format_as_rules(knowledge: DistilledKnowledge) -> str:
    """Format distilled knowledge as CLAUDE.md-compatible rules."""
    lines: list[str] = []

    lines.append(f"## Learned: {knowledge.title}")
    lines.append(
        f"<!-- Source: {knowledge.source_url} | Distilled: {date.today().isoformat()} -->"
    )

    for principle in knowledge.principles:
        lines.append(f"- {principle}")

    for anti_pattern in knowledge.anti_patterns:
        lines.append(f"- DO NOT: {anti_pattern}")

    return "\n".join(lines) + "\n"


def format_as_memory(knowledge: DistilledKnowledge) -> str:
    """Format distilled knowledge as a Claude Code memory file with frontmatter."""
    slug = slugify(knowledge.title)
    description = knowledge.summary[:100]

    lines: list[str] = []

    lines.append("---")
    lines.append(f"name: {slug}")
    lines.append(f"description: {description}")
    lines.append("type: reference")
    lines.append("---")

    lines.append("")
    lines.append(f"# {knowledge.title}")
    lines.append("")
    lines.append(f"Source: {knowledge.source_url}")

    if knowledge.principles:
        lines.append("")
        lines.append("## Key Principles")
        lines.append(_bulleted_list(knowledge.principles))

    if knowledge.patterns:
        lines.append("")
        lines.append("## Patterns")
        lines.append(_bulleted_list(knowledge.patterns))

    if knowledge.anti_patterns:
        lines.append("")
        lines.append("## Anti-Patterns")
        lines.append(_bulleted_list(knowledge.anti_patterns))

    if knowledge.key_quotes:
        lines.append("")
        lines.append("## Key Quotes")
        lines.append(_bulleted_list(knowledge.key_quotes))

    return "\n".join(lines) + "\n"


def format_raw_content(
    title: str,
    source_url: str,
    source_type: str,
    content: str,
) -> str:
    """Wrap raw ingested content in a structured markdown template with metadata."""
    today = date.today().isoformat()

    lines: list[str] = []

    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"> Source: {source_url} ({source_type})")
    lines.append(f"> Captured on: {today}")
    lines.append("")
    lines.append("## Content")
    lines.append("")
    lines.append(content)

    return "\n".join(lines) + "\n"
