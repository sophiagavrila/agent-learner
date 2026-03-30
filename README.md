# agent-learner

Ingest knowledge from any source — YouTube videos, web articles, local files — distill it into actionable principles via Claude, and output agent-ready formats that coding agents can immediately consume.

## Install

```bash
uv pip install -e .
```

Or run directly with uv:

```bash
uv run agent-learner <source>
```

### Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended)
- For AI-powered distillation: either `ANTHROPIC_API_KEY` env var or [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI installed and authenticated

## Usage

```bash
# YouTube video → knowledge card
agent-learner "https://www.youtube.com/watch?v=VIDEO_ID" -o output/video.md

# Web article → CLAUDE.md rules
agent-learner "https://example.com/article" -f rules -o learned_rules.md

# Any source → Claude Code memory file
agent-learner "https://example.com/article" -f memory -o memory_file.md

# Raw structured content (no distillation, no API key needed)
agent-learner "https://example.com/article" --no-distill -o raw.md

# Local file
agent-learner ./notes.txt -f knowledge -o distilled.md
```

### Options

| Flag | Description |
|------|-------------|
| `--format`, `-f` | Output format: `knowledge` (default), `rules`, `memory`, `raw` |
| `--output`, `-o` | Output file path (default: stdout) |
| `--no-distill` | Skip AI distillation, output structured raw content |
| `--languages`, `-l` | Preferred transcript languages for YouTube (default: `en`) |

### Source auto-detection

The tool automatically detects the source type from the input:

- **YouTube**: Any `youtube.com/watch`, `youtu.be/`, `youtube.com/shorts/`, or `youtube.com/embed/` URL
- **Web**: Any `http://` or `https://` URL
- **File**: Anything else (treated as a local file path)

## Output Formats

### `knowledge` (default)

Structured markdown knowledge card with numbered principles, patterns, anti-patterns, key quotes, tools mentioned, and applicable contexts. Best for human review and comprehensive reference.

### `rules`

Compact CLAUDE.md-appendable block. Principles become bullet rules, anti-patterns become `DO NOT:` rules. Designed to be appended directly to a `CLAUDE.md` file:

```bash
agent-learner "https://youtu.be/VIDEO" -f rules >> CLAUDE.md
```

### `memory`

Claude Code memory file with YAML frontmatter (`name`, `description`, `type: reference`). Drop directly into `.claude/projects/.../memory/`:

```bash
agent-learner "https://youtu.be/VIDEO" -f memory -o ~/.claude/projects/my-project/memory/learned_topic.md
```

### `raw`

Structured markdown wrapper around raw ingested content. No distillation, no API key required. Useful for archiving or feeding into other tools.

## Architecture

```
agent_learner/
├── cli.py                  # CLI entry point and argument parsing
├── sources.py              # Source type detection, ingestion routing
├── distill.py              # Claude API distillation + heuristic fallback
├── output.py               # 4 output format renderers
└── ingest/
    ├── youtube_metadata.py # yt-dlp metadata extraction (15 fields)
    ├── youtube_transcript.py # youtube-transcript-api with cascading fallback
    └── web.py              # trafilatura web content extraction
```

### Pipeline

```
Source (URL/file)
  → detect_source_type()     # auto-detect YouTube/web/file
  → ingest()                 # extract content + metadata
  → distill()                # Claude API or heuristic fallback
  → format_*()               # render to chosen output format
```

### Distillation

The distillation engine extracts actionable knowledge using Claude. It focuses on **what to do** and **what to avoid**, not summaries:

- **Principles**: Imperative rules ("Always X", "Never Y", "When X, do Y")
- **Patterns**: Reusable workflows and approaches
- **Anti-patterns**: What to avoid and why it fails
- **Key quotes**: Near-exact impactful statements
- **Tools mentioned**: Specific named tools, libraries, frameworks
- **Applicable contexts**: Concrete situations where the knowledge applies

**Auth fallback chain**: `ANTHROPIC_API_KEY` → `claude` CLI subprocess → heuristic regex extraction

## Agent Integration

### Feed knowledge to Claude Code

```bash
# Append rules directly to project instructions
agent-learner "https://youtu.be/VIDEO" -f rules >> CLAUDE.md

# Create a memory file
agent-learner "https://youtu.be/VIDEO" -f memory \
  -o ~/.claude/projects/my-project/memory/topic.md
# Then add a pointer in MEMORY.md
```

### Feed knowledge to Copilot

```bash
# Append to Copilot instructions
agent-learner "https://example.com/best-practices" -f rules \
  >> .github/copilot-instructions.md
```

### Feed knowledge to Codex

```bash
# Append to Codex agent instructions
agent-learner "https://example.com/patterns" -f rules >> AGENTS.md
```

### Batch learning

```bash
# Learn from multiple sources
for url in \
  "https://youtu.be/VIDEO1" \
  "https://youtu.be/VIDEO2" \
  "https://example.com/article"; do
  agent-learner "$url" -f rules >> CLAUDE.md
done
```

## Development

```bash
# Install dev dependencies
uv sync

# Run tests
uv run pytest tests/ -v

# Run the tool
uv run agent-learner "https://youtu.be/dQw4w9WgXcQ"
```

## Dependencies

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — YouTube metadata extraction
- [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) — Transcript fetching with language fallback
- [trafilatura](https://github.com/adbar/trafilatura) — Web article content extraction
- [anthropic](https://github.com/anthropics/anthropic-sdk-python) — Claude API client for distillation
