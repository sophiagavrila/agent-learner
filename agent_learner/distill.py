from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

from anthropic import Anthropic


@dataclass
class DistilledKnowledge:
    title: str
    source_url: str
    source_type: str  # "youtube", "web", "file"
    summary: str  # 2-3 sentence summary
    principles: list[str] = field(default_factory=list)  # "Always X", "Never Y", "When X, do Y"
    patterns: list[str] = field(default_factory=list)  # Reusable approaches/workflows
    anti_patterns: list[str] = field(default_factory=list)  # What to avoid and why
    key_quotes: list[str] = field(default_factory=list)  # Impactful statements
    tools_mentioned: list[str] = field(default_factory=list)  # Tools, libraries, frameworks
    applicable_contexts: list[str] = field(default_factory=list)  # "debugging", "architecture", etc.


_MODEL = "claude-sonnet-4-20250514"

_SYSTEM_PROMPT = """\
You are a knowledge distillation engine. Your job is to extract actionable \
principles from content that an AI coding agent can apply in its daily work.

Focus on WHAT TO DO and WHAT TO AVOID, not summaries. Extract concrete, \
specific rules — not vague platitudes. Each principle should be a clear \
instruction that changes behavior.

Rules for extraction:
- Principles must be imperative: "Always X", "Never Y", "When X, do Y"
- Patterns must describe a reusable workflow or approach, not a one-off tip
- Anti-patterns must explain WHAT to avoid AND WHY it fails
- Key quotes must be exact or near-exact — do not paraphrase
- Tools mentioned must be specific names (e.g. "pytest", "Docker"), not generic categories
- Applicable contexts should be concrete situations: "code review", "debugging \
production issues", "designing APIs", "writing tests"
- The summary should be 2-3 sentences capturing the core thesis

Respond with ONLY a JSON object matching this schema (no markdown fences):
{
  "summary": "string",
  "principles": ["string"],
  "patterns": ["string"],
  "anti_patterns": ["string"],
  "key_quotes": ["string"],
  "tools_mentioned": ["string"],
  "applicable_contexts": ["string"]
}

If a category has no relevant items, use an empty list. \
Do not invent content that is not supported by the source material.\
"""


def _get_client() -> Anthropic | None:
    """Try to build an Anthropic SDK client. Returns None if no credentials."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        return Anthropic(api_key=api_key)
    return None


def _distill_via_cli(user_message: str) -> str:
    """Distill content using the claude CLI subprocess."""
    if not shutil.which("claude"):
        raise RuntimeError(
            "No Anthropic API key and no 'claude' CLI found.\n"
            "Install Claude Code or set ANTHROPIC_API_KEY."
        )

    # Write content to a temp file to avoid shell escaping issues
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    ) as f:
        f.write(user_message)
        tmp_path = f.name

    try:
        prompt = (
            f"{_SYSTEM_PROMPT}\n\n"
            f"Read the content from {tmp_path} and respond with ONLY the JSON object."
        )
        # Strip proxy env vars so claude CLI uses its own OAuth auth
        env = {k: v for k, v in os.environ.items()
               if k not in ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN")}
        env["CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"] = ""
        result = subprocess.run(
            ["claude", "-p", prompt, "--allowedTools", "Read"],
            capture_output=True,
            text=True,
            timeout=180,
            env=env,
        )
        if result.returncode != 0:
            raise RuntimeError(f"claude CLI failed: {result.stderr}")
        return result.stdout
    finally:
        os.unlink(tmp_path)


def _parse_response(raw_text: str) -> dict:
    """Extract JSON from the model response, handling optional markdown fences."""
    text = raw_text.strip()
    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    return json.loads(text)


def distill(
    title: str,
    content: str,
    source_url: str,
    source_type: str,
) -> DistilledKnowledge:
    """Distill raw content into actionable knowledge using Claude.

    Args:
        title: Title of the source material.
        content: Full text content to distill.
        source_url: URL of the source (or file path for local files).
        source_type: One of "youtube", "web", "file".

    Returns:
        A DistilledKnowledge dataclass with structured, actionable knowledge.

    Raises:
        RuntimeError: If the API key is missing or the API call fails.
    """
    client = _get_client()

    user_message = (
        f"Title: {title}\n"
        f"Source: {source_url}\n"
        f"Type: {source_type}\n\n"
        f"--- BEGIN CONTENT ---\n{content}\n--- END CONTENT ---"
    )

    if client:
        # SDK path: direct API call
        response = client.messages.create(
            model=_MODEL,
            max_tokens=4096,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw_text = response.content[0].text
    else:
        # CLI fallback: use claude CLI subprocess
        print("Using claude CLI for distillation...", file=sys.stderr)
        raw_text = _distill_via_cli(user_message)
    parsed = _parse_response(raw_text)

    return DistilledKnowledge(
        title=title,
        source_url=source_url,
        source_type=source_type,
        summary=parsed.get("summary", ""),
        principles=parsed.get("principles", []),
        patterns=parsed.get("patterns", []),
        anti_patterns=parsed.get("anti_patterns", []),
        key_quotes=parsed.get("key_quotes", []),
        tools_mentioned=parsed.get("tools_mentioned", []),
        applicable_contexts=parsed.get("applicable_contexts", []),
    )


# ---------------------------------------------------------------------------
# Fallback: heuristic-based distillation (no API required)
# ---------------------------------------------------------------------------

_IMPERATIVE_PATTERNS = re.compile(
    r"^(?:always|never|do not|don't|avoid|ensure|make sure|use|prefer|consider|remember|try to|stop|start|keep)\b",
    re.IGNORECASE,
)

_MODAL_PATTERNS = re.compile(
    r"\b(?:should|must|ought to|need to|have to|has to)\b",
    re.IGNORECASE,
)

_QUOTE_PATTERN = re.compile(r'"([^"]{15,})"')

_CONTEXT_KEYWORDS: dict[str, list[str]] = {
    "debugging": ["debug", "bug", "error", "fix", "trace", "breakpoint", "log"],
    "testing": ["test", "assert", "mock", "coverage", "spec", "tdd", "unit test"],
    "architecture": ["architect", "design", "pattern", "system", "module", "layer", "decouple"],
    "code review": ["review", "pr", "pull request", "feedback", "approve"],
    "performance": ["perf", "latency", "throughput", "cache", "optimize", "slow", "fast"],
    "security": ["security", "auth", "vulnerab", "encrypt", "token", "secret"],
    "deployment": ["deploy", "ci/cd", "pipeline", "release", "rollback", "staging"],
    "refactoring": ["refactor", "clean", "simplif", "extract", "rename", "restructur"],
    "api design": ["api", "endpoint", "rest", "graphql", "schema", "contract"],
    "documentation": ["document", "readme", "comment", "docstring"],
}

_TOOL_PATTERNS = re.compile(
    r"\b(?:"
    r"[A-Z][a-z]+(?:[A-Z][a-z]+)+"  # CamelCase (e.g. TypeScript, GraphQL)
    r"|[a-z]+(?:-[a-z]+)+"  # kebab-case tools (e.g. docker-compose)
    r")\b"
)

# Common words that match tool patterns but are not tools
_TOOL_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "about",
    "than", "then", "because", "before", "after", "between", "through",
    "should", "would", "could", "going", "something", "everything",
    "anything", "nothing", "someone", "everyone", "anyone", "yourself",
    "myself", "itself", "without", "within", "however", "whatever",
    "whenever", "wherever", "whether", "instead", "already", "actually",
    "basically", "probably", "definitely", "certainly", "especially",
    "sometimes", "understand", "important", "different", "together",
    "absolutely", "completely", "essentially", "particularly",
    "unfortunately", "interesting", "performance", "experience",
    "otherwise", "information", "application", "development",
    "production", "development",
}


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences, handling common abbreviations."""
    # Rough sentence splitting — good enough for heuristic extraction
    parts = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in parts if len(s.strip()) > 10]


def _detect_contexts(text: str) -> list[str]:
    """Detect applicable contexts from content using keyword matching."""
    lower = text.lower()
    found = []
    for context, keywords in _CONTEXT_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            found.append(context)
    return found


def _extract_tools(text: str) -> list[str]:
    """Extract tool/library/framework names from content."""
    candidates = set(_TOOL_PATTERNS.findall(text))
    # Filter out stopwords and keep only plausible tool names
    return sorted(
        name for name in candidates
        if name.lower() not in _TOOL_STOPWORDS and len(name) >= 3
    )


def distill_heuristically(
    *,
    title: str,
    content: str,
    source_url: str,
    source_type: str,
) -> DistilledKnowledge:
    """Distill content without model access.

    This fallback is intentionally deterministic so the learn flow remains
    useful in fresh environments and in offline tests.
    """
    sentences = _split_sentences(content)
    summary_sentences = sentences[:3]
    summary = " ".join(summary_sentences)
    if not summary:
        summary = f"Captured source content for {title}."

    principles: list[str] = []
    patterns: list[str] = []
    anti_patterns: list[str] = []
    key_quotes: list[str] = []

    for sentence in sentences:
        stripped = sentence.strip().rstrip(".")
        if not stripped:
            continue
        lower = stripped.lower()
        if re.match(r"^(?:never|do not|don't|avoid)\b", lower):
            anti_patterns.append(stripped)
        elif _IMPERATIVE_PATTERNS.search(stripped):
            principles.append(stripped)
        elif _MODAL_PATTERNS.search(stripped):
            patterns.append(stripped)

    for match in _QUOTE_PATTERN.finditer(content):
        quote = match.group(1).strip()
        if len(quote) > 15:
            key_quotes.append(quote)

    return DistilledKnowledge(
        title=title,
        source_url=source_url,
        source_type=source_type,
        summary=summary,
        principles=list(dict.fromkeys(principles))[:20],
        patterns=list(dict.fromkeys(patterns))[:20],
        anti_patterns=list(dict.fromkeys(anti_patterns))[:20],
        key_quotes=list(dict.fromkeys(key_quotes))[:10],
        tools_mentioned=_extract_tools(content),
        applicable_contexts=_detect_contexts(content),
    )


def distill_raw(title: str, content: str) -> str:
    """Distill content into structured markdown without using the Claude API.

    Uses heuristic sentence classification to extract principles, patterns,
    and quotes. This is the fallback when no API key is available.

    Args:
        title: Title of the source material.
        content: Full text content to distill.

    Returns:
        Structured markdown string with extracted knowledge.
    """
    knowledge = distill_heuristically(
        title=title,
        content=content,
        source_url="",
        source_type="raw",
    )

    # Build structured markdown output
    sections: list[str] = [f"# {title}\n"]

    if knowledge.principles:
        sections.append("## Principles\n")
        for p in knowledge.principles:
            sections.append(f"- {p}")
        sections.append("")

    if knowledge.patterns:
        sections.append("## Guidance\n")
        for g in knowledge.patterns:
            sections.append(f"- {g}")
        sections.append("")

    if knowledge.key_quotes:
        sections.append("## Key Quotes\n")
        for q in knowledge.key_quotes:
            sections.append(f'> "{q}"')
            sections.append("")

    if knowledge.tools_mentioned:
        sections.append("## Tools & Technologies Mentioned\n")
        sections.append(", ".join(knowledge.tools_mentioned))
        sections.append("")

    if knowledge.applicable_contexts:
        sections.append("## Applicable Contexts\n")
        sections.append(", ".join(knowledge.applicable_contexts))
        sections.append("")

    if (
        not knowledge.principles
        and not knowledge.patterns
        and not knowledge.key_quotes
    ):
        sections.append("_No actionable principles could be extracted with heuristic analysis._\n")
        sections.append("Set ANTHROPIC_API_KEY to use AI-powered distillation.")

    return "\n".join(sections)
