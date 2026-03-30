# agent-learner

Turn any YouTube video, web article, or local file into actionable rules your coding agent can follow immediately.

## What this does

You give it a URL. It extracts the content, sends it through Claude for distillation, and outputs structured principles, patterns, and anti-patterns in a format your agent already understands.

```
┌─────────────┐     ┌───────────┐     ┌───────────┐     ┌──────────────────┐
│  YouTube /  │────>│  Extract  │────>│  Distill  │────>│  Agent-ready     │
│  Web / File │     │  content  │     │  via Claude│     │  output file     │
└─────────────┘     └───────────┘     └───────────┘     └──────────────────┘
                     yt-dlp            Claude API         CLAUDE.md rules
                     trafilatura        or claude CLI      memory files
                     file read          or heuristic       knowledge cards
```

**Example**: A 2-hour YouTube talk becomes 14 principles, 8 patterns, and 7 anti-patterns your agent applies on the next task.

## Quick start

### 1. Install

```bash
uv pip install -e .
```

### 2. Configure distillation (pick one)

| Method | Setup | Best for |
|--------|-------|----------|
| Claude Code CLI | Install [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and authenticate | Already using Claude Code |
| API key | `export ANTHROPIC_API_KEY='sk-ant-...'` | Direct API access |
| No distillation | Pass `--no-distill` | Quick extraction, no API needed |

### 3. Run it

```bash
uv run agent-learner "https://www.youtube.com/watch?v=XyQ4ZTS5dGw" -o output/learned.md
```

You should see:

```
Detected source: youtube
Ingesting content...
Ingested: Agentic Engineering in Action with Mitchell Hashimoto (156,528 chars)
Distilling knowledge via Claude...
Using claude CLI for distillation...
Extracted 14 principles, 8 patterns, 7 anti-patterns
Output written to: output/learned.md
Done: Agentic Engineering in Action with Mitchell Hashimoto
```

### 4. Use the result

Append the output to your agent's instruction file:

```bash
# Claude Code
agent-learner "https://youtu.be/VIDEO" -f rules >> CLAUDE.md

# GitHub Copilot
agent-learner "https://youtu.be/VIDEO" -f rules >> .github/copilot-instructions.md

# OpenAI Codex
agent-learner "https://youtu.be/VIDEO" -f rules >> AGENTS.md
```

## Sources

The tool auto-detects the source type from the input — no flags needed.

| Input | Detected as | Extractor |
|-------|-------------|-----------|
| `youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...` | YouTube | yt-dlp + youtube-transcript-api |
| Any `http://` or `https://` URL | Web article | trafilatura |
| Anything else | Local file | file read |

```bash
# YouTube video
agent-learner "https://www.youtube.com/watch?v=XyQ4ZTS5dGw"

# Web article
agent-learner "https://en.wikipedia.org/wiki/Test-driven_development"

# Local file
agent-learner ./meeting-notes.txt
```

## Output formats

Four formats, each designed for a different use case. All produce markdown.

| Format | Flag | Purpose | Where it goes |
|--------|------|---------|---------------|
| `knowledge` | `-f knowledge` (default) | Full reference with summary, numbered lists, quotes, tools | Human review, project docs |
| `rules` | `-f rules` | Compact bullet rules + `DO NOT:` lines | Append to `CLAUDE.md`, `copilot-instructions.md`, `AGENTS.md` |
| `memory` | `-f memory` | YAML frontmatter + structured sections | Drop into `.claude/projects/.../memory/` |
| `raw` | `-f raw` | Structured wrapper around raw content, no distillation | Archiving, piping to other tools |

### Side-by-side: same source, different formats

**`-f rules`** — goes straight into `CLAUDE.md`:

```markdown
## Learned: https://en.wikipedia.org/wiki/Test-driven_development
<!-- Source: ... | Distilled: 2026-03-30 -->
- Always write the test before writing the production code
- Never write production code without a corresponding failing test
- DO NOT: Testing implementation details instead of behavior
- DO NOT: Creating dependencies between test cases where execution order matters
```

**`-f memory`** — drop into `.claude/projects/.../memory/`:

```markdown
---
name: test-driven-development
description: TDD is a disciplined coding methodology where you write a failing test bef
type: reference
---

# Test-driven Development

## Key Principles
- Always write the test before writing the implementation code
- Run all tests after every change, not just the new test
```

**`-f knowledge`** — full reference card:

```markdown
# Agentic Engineering in Action with Mitchell Hashimoto

> Source: https://www.youtube.com/watch?v=XyQ4ZTS5dGw (youtube)
> Distilled on: 2026-03-30

## Summary
Mitchell Hashimoto shares his workflow for using AI coding agents...

## Principles
1. Always provide the architectural shape of the solution in your prompt
2. Run the generated code first to verify it works before reviewing quality
...

## Anti-Patterns
1. Vibe coding without review: Going from feature to feature without...
```

## CLI reference

```
agent-learner <source> [options]
```

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--format` | `-f` | `knowledge` | Output format: `knowledge`, `rules`, `memory`, `raw` |
| `--output` | `-o` | stdout | Write to file instead of printing |
| `--no-distill` | | | Skip Claude distillation, output structured raw content |
| `--languages` | `-l` | `en` | Preferred transcript language for YouTube |

## How it works

### Ingestion

**YouTube** pulls two things in parallel: metadata via yt-dlp (title, channel, chapters, tags, view count — 15 fields total) and the full transcript via youtube-transcript-api. Transcript fetching uses a cascading fallback: manual transcript in your language, then generated, then any available language.

**Web articles** use trafilatura, which strips navigation, ads, and boilerplate to extract the article body, author, and publish date.

**Local files** are read as-is.

### Distillation

The extracted content goes to Claude with a system prompt that forces structured JSON output. The prompt focuses on extracting actionable rules, not summaries:

- **Principles**: Imperative instructions ("Always X", "Never Y", "When X, do Y")
- **Patterns**: Reusable workflows — a sequence of steps you repeat
- **Anti-patterns**: What to avoid, paired with why it fails
- **Key quotes**: Near-exact statements worth preserving
- **Tools mentioned**: Specific named tools, libraries, frameworks
- **Applicable contexts**: Concrete situations like "code review" or "debugging production issues"

**Auth fallback chain**: The distiller tries these in order:

```
ANTHROPIC_API_KEY env var
       │
       ├── found ──> Anthropic SDK direct call
       │
       └── not found
              │
              ├── claude CLI installed ──> subprocess call (uses your existing auth)
              │
              └── neither ──> heuristic regex extraction (no API needed)
```

### Formatting

The distilled knowledge is rendered into your chosen format. Each format is a pure function: `DistilledKnowledge` dataclass in, markdown string out.

## Project structure

```
agent_learner/
├── cli.py                       # Argument parsing, orchestration
├── sources.py                   # Auto-detect source type, route to ingestor
├── distill.py                   # Claude API distillation + heuristic fallback
├── output.py                    # 4 output format renderers
└── ingest/
    ├── youtube_metadata.py      # yt-dlp: 15-field VideoMetadata dataclass
    ├── youtube_transcript.py    # youtube-transcript-api: cascading language fallback
    └── web.py                   # trafilatura: article extraction
tests/
    └── test_youtube_parser.py   # 29 tests: URL parsing, formatting, output formats
output/
    ├── agentic_knowledge.md     # Example: Mitchell Hashimoto talk
    └── tdd_knowledge.md         # Example: TDD Wikipedia article
```

## Recipes

### Teach your agent from a conference talk

```bash
agent-learner "https://www.youtube.com/watch?v=XyQ4ZTS5dGw" \
  -f rules -o learned_rules.md
cat learned_rules.md >> CLAUDE.md
```

### Build a memory file for Claude Code

```bash
agent-learner "https://example.com/best-practices" \
  -f memory -o ~/.claude/projects/my-project/memory/best_practices.md
# Then add a line to MEMORY.md pointing to the file
```

### Batch-learn from multiple sources

```bash
urls=(
  "https://www.youtube.com/watch?v=VIDEO1"
  "https://www.youtube.com/watch?v=VIDEO2"
  "https://example.com/style-guide"
)
for url in "${urls[@]}"; do
  agent-learner "$url" -f rules >> CLAUDE.md
done
```

### Archive raw content without distillation

```bash
# No API key needed
agent-learner "https://example.com/article" --no-distill -o archive/article.md
```

## Development

```bash
# Install with dev dependencies
uv sync

# Run tests (29 tests, ~0.5s)
uv run pytest tests/ -v

# Run the tool directly
uv run agent-learner "https://youtu.be/dQw4w9WgXcQ"
```

## Dependencies

| Package | Purpose |
|---------|---------|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | YouTube metadata extraction |
| [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) | Transcript fetching with language fallback |
| [trafilatura](https://github.com/adbar/trafilatura) | Web article content extraction |
| [anthropic](https://github.com/anthropics/anthropic-sdk-python) | Claude API client for distillation |
