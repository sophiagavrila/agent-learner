```
                           __        __
   ____ _____ ____  ____  / /_      / /__  ____ __________  ___  _____
  / __ `/ __ `/ _ \/ __ \/ __/_____/ / _ \/ __ `/ ___/ __ \/ _ \/ ___/
 / /_/ / /_/ /  __/ / / / /_/_____/ /  __/ /_/ / /  / / / /  __/ /
 \__,_/\__, /\___/_/ /_/\__/     /_/\___/\__,_/_/  /_/ /_/\___/_/
       /____/
 ______________________________________________________________________
  youtube | articles | files  -->  distill  -->  agent rules
```

# agent-learner

Turn any YouTube video, web article, or local file into durable, agent-ready knowledge your coding agent can recall immediately.

## What this does

```
        .  |  .
         \ | /              You give it a URL.
      .---'-'---.           It extracts the content, sends it through
      |         |           Claude for distillation, and outputs
      | [o] [o] |           structured principles, patterns, and
      |         |           anti-patterns in a format your agent
      |  .---.  |           already understands.
      |  |>_ |  |
      |  '---'  |           A 2-hour YouTube talk becomes 14 principles,
      '----+----'           8 patterns, and 7 anti-patterns your agent
        .--+--.             applies on the next task.
        |=====|
        |=====|
        '-----'
```

```
 ┌─────────────┐      ┌───────────┐      ┌───────────┐      ┌────────────┐
 │             │      │           │      │           │      │            │
 │  YouTube /  │─────>│  Extract  │─────>│  Distill  │─────>│  Agent-    │
 │  Web / File │      │  content  │      │ via Claude │      │  ready     │
 │             │      │           │      │           │      │  output    │
 └─────────────┘      └───────────┘      └───────────┘      └────────────┘
                        yt-dlp             Claude API         CLAUDE.md
                        trafilatura        claude CLI          memory files
                        file read          heuristic           knowledge cards
```

## Quick start

### 1. Install for local use

```bash
uv pip install -e .
```

### 2. Configure distillation (pick one)

| Method | Setup | Best for |
|--------|-------|----------|
| Claude Code CLI | Install [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and authenticate | Already using Claude Code |
| API key | `export ANTHROPIC_API_KEY='sk-ant-...'` | Direct API access |
| Offline heuristic | `learn --no-ai` or legacy `--no-distill` | Quick extraction/learning, no API needed |

### 3. Learn from a source

```bash
uv run agent-learner learn "https://www.youtube.com/watch?v=XyQ4ZTS5dGw"
```

You should see:

```
Learned: Agentic Engineering in Action
  source_id:       youtube-XyQ4ZTS5dGw
  distillation:    claude
  source_page:     ~/.agent-learner/wiki/sources/youtube-XyQ4ZTS5dGw.md
  raw_content:     ~/.agent-learner/raw/youtube-XyQ4ZTS5dGw.md
  context_pack:    ~/.agent-learner/wiki/context/youtube-XyQ4ZTS5dGw.md
  latest_context:  ~/.agent-learner/LATEST.md
```

The learned store defaults to `~/.agent-learner`. For GitHub durability across machines, point `AGENT_LEARNER_HOME` at a cloned Git-backed knowledge repo:

```bash
export AGENT_LEARNER_HOME="$HOME/Documents/workspace/agent-learner-knowledge"
git init "$AGENT_LEARNER_HOME"
uv run agent-learner learn "https://youtu.be/VIDEO"
git -C "$AGENT_LEARNER_HOME" add .
git -C "$AGENT_LEARNER_HOME" commit -m "learn youtube video"
```

### 4. Recall what was learned

```bash
uv run agent-learner recall "testing feedback loops"
```

With no query, recall returns the latest learned context packs:

```bash
uv run agent-learner recall
```

### 5. Use inside Copilot CLI

This repo includes a Copilot CLI extension at `.github/extensions/agent-learner/extension.mjs`.

**Project use:** run Copilot from this repo and reload extensions. Copilot gets two tools:

- `agent_learner_learn` — learn from a YouTube URL, article URL, or local file
- `agent_learner_recall` — recall latest or query-matching learned context

**Global use:** install the CLI on your PATH, then copy the extension into the user extension directory:

```bash
uv tool install -e .
mkdir -p ~/.copilot/extensions/agent-learner
cp .github/extensions/agent-learner/extension.mjs ~/.copilot/extensions/agent-learner/extension.mjs
```

Then paste a source into Copilot with a natural instruction:

```text
Learn this video and use it as context for future agent workflows:
https://www.youtube.com/watch?v=XyQ4ZTS5dGw
```

Copilot can call `agent_learner_learn`, then use the returned source page, raw transcript/content path, and context pack immediately.

### Legacy one-shot output

You can still render a one-shot output file without writing to the learned store:

```bash
# Claude Code
agent-learner "https://youtu.be/VIDEO" -f rules >> CLAUDE.md

# GitHub Copilot
agent-learner "https://youtu.be/VIDEO" -f rules >> .github/copilot-instructions.md

# OpenAI Codex
agent-learner "https://youtu.be/VIDEO" -f rules >> AGENTS.md
```

## Sources

The tool auto-detects the source type from the input -- no flags needed.

```
                .  |  .
                 \ | /
              .---'-'---.
              |  [o][o] |
              |  |>_ |  |
              '----+----'
              _____|_____
             /     |     \
            v      v      v
      ┌──────┐ ┌──────┐ ┌──────┐
      │  YT  │ │ Web  │ │ File │
      └──┬───┘ └──┬───┘ └──┬───┘
         │        │        │
         v        v        v
      yt-dlp   trafilat.  read()
```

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

```
                     ┌──────────────────────────────────────┐
                     │        DistilledKnowledge            │
                     │  principles | patterns | anti-patterns│
                     │  quotes | tools | contexts           │
                     └───┬────────┬────────┬────────┬───────┘
                         │        │        │        │
                         v        v        v        v
                    ┌────────┐┌───────┐┌───────┐┌───────┐
                    │knowledge││ rules ││memory ││  raw  │
                    └────────┘└───────┘└───────┘└───────┘
                     full       CLAUDE   .claude   no API
                     reference  .md      memory/   needed
                     card       append   drop-in
```

| Format | Flag | Purpose | Where it goes |
|--------|------|---------|---------------|
| `knowledge` | `-f knowledge` (default) | Full reference with summary, numbered lists, quotes, tools | Human review, project docs |
| `rules` | `-f rules` | Compact bullet rules + `DO NOT:` lines | Append to `CLAUDE.md`, `copilot-instructions.md`, `AGENTS.md` |
| `memory` | `-f memory` | YAML frontmatter + structured sections | Drop into `.claude/projects/.../memory/` |
| `raw` | `-f raw` | Structured wrapper around raw content, no distillation | Archiving, piping to other tools |

### Side-by-side: same source, different formats

**`-f rules`** -- goes straight into `CLAUDE.md`:

```markdown
## Learned: https://en.wikipedia.org/wiki/Test-driven_development
<!-- Source: ... | Distilled: 2026-03-30 -->
- Always write the test before writing the production code
- Never write production code without a corresponding failing test
- DO NOT: Testing implementation details instead of behavior
- DO NOT: Creating dependencies between test cases where execution order matters
```

**`-f memory`** -- drop into `.claude/projects/.../memory/`:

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

**`-f knowledge`** -- full reference card:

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
agent-learner learn <source> [options]
agent-learner recall [query] [options]
```

### Durable learning commands

| Command | Purpose |
|---------|---------|
| `agent-learner learn <source>` | Ingest, distill, and persist a source into the learned store |
| `agent-learner recall [query]` | Return latest or query-matching agent context packs |

| Learn flag | Default | Description |
|------------|---------|-------------|
| `--store` | `AGENT_LEARNER_HOME` or `~/.agent-learner` | Knowledge store root |
| `--no-ai` | false | Force deterministic heuristic distillation |
| `--json` | false | Print machine-readable JSON for extensions/automation |

| Recall flag | Default | Description |
|-------------|---------|-------------|
| `--store` | `AGENT_LEARNER_HOME` or `~/.agent-learner` | Knowledge store root |
| `--limit` | `3` | Maximum context packs to return |
| `--json` | false | Print machine-readable JSON for extensions/automation |

### Legacy one-shot flags

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--format` | `-f` | `knowledge` | Output format: `knowledge`, `rules`, `memory`, `raw` |
| `--output` | `-o` | stdout | Write to file instead of printing |
| `--no-distill` | | | Skip Claude distillation, output structured raw content |
| `--languages` | `-l` | `en` | Preferred transcript language for YouTube |

## How it works

### Ingestion

**YouTube** pulls two things in parallel: metadata via yt-dlp (title, channel, chapters, tags, view count -- 15 fields total) and the full transcript via youtube-transcript-api. Transcript fetching uses a cascading fallback: manual transcript in your language, then generated, then any available language.

**Web articles** use trafilatura, which strips navigation, ads, and boilerplate to extract the article body, author, and publish date.

**Local files** are read as-is.

### Distillation

The extracted content goes to Claude with a system prompt that forces structured JSON output. The prompt focuses on extracting actionable rules, not summaries:

- **Principles**: Imperative instructions ("Always X", "Never Y", "When X, do Y")
- **Patterns**: Reusable workflows -- a sequence of steps you repeat
- **Anti-patterns**: What to avoid, paired with why it fails
- **Key quotes**: Near-exact statements worth preserving
- **Tools mentioned**: Specific named tools, libraries, frameworks
- **Applicable contexts**: Concrete situations like "code review" or "debugging production issues"

**Auth fallback chain**: The distiller tries these in order:

```
  ANTHROPIC_API_KEY
         │
         ├── found ───────> Anthropic SDK direct call
         │
         └── not found
                │
                ├── claude CLI ──> subprocess (uses your existing auth)
                │
                └── neither ─────> heuristic regex extraction
                                   (no API needed)
```

### Formatting

The distilled knowledge is rendered into your chosen format. Each format is a pure function: `DistilledKnowledge` dataclass in, markdown string out.

## Project structure

```
agent_learner/
├── cli.py                       # Argument parsing, orchestration
├── learn.py                     # Durable learn/recall store logic
├── learn_cli.py                 # learn/recall command handlers
├── sources.py                   # Auto-detect source type, route to ingestor
├── distill.py                   # Claude API distillation + heuristic fallback
├── output.py                    # 4 output format renderers
└── ingest/
    ├── youtube_metadata.py      # yt-dlp: 15-field VideoMetadata dataclass
    ├── youtube_transcript.py    # youtube-transcript-api: cascading language fallback
    └── web.py                   # trafilatura: article extraction
tests/
    ├── test_youtube_parser.py
    ├── test_learn_flow.py       # Durable learn/recall evals
    └── test_copilot_extension.py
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

# Run tests
uv run --extra dev pytest tests/ -q

# Run the tool directly
uv run agent-learner learn "https://youtu.be/dQw4w9WgXcQ"
```

## Dependencies

| Package | Purpose |
|---------|---------|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | YouTube metadata extraction |
| [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) | Transcript fetching with language fallback |
| [trafilatura](https://github.com/adbar/trafilatura) | Web article content extraction |
| [anthropic](https://github.com/anthropics/anthropic-sdk-python) | Claude API client for distillation |
