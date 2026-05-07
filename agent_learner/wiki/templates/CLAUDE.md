# Wiki Schema (CLAUDE.md)

This file is the contract between you (the LLM) and the knowledge wiki living
under `wiki/`. Read it before every write. Follow it verbatim.

## Directory layout

```
<root>/
├── CLAUDE.md           # this schema file — do not overwrite
├── raw/                # immutable source snapshots; NEVER write anything here
│                       #   except the single copy the ingest pipeline makes
└── wiki/
    ├── INDEX.md        # append-only index, grouped by section headings
    ├── LOG.md          # append-only audit trail of ingest events
    ├── sources/        # one page per ingested source
    ├── entities/       # one page per proper-noun entity
    ├── concepts/       # one page per abstract concept
    ├── strategies/     # (reserved for future milestones)
    └── context/        # agent-ready context packs produced by `learn`
```

## Writing rules

- **Never touch `raw/`.** The pipeline copies each source there exactly once.
  Treat it as read-only forever after.
- **Only write inside `wiki/`** (and update this `CLAUDE.md` if the schema
  itself evolves — coordinate with the project owner first).
- **Every page has frontmatter** with all five required keys populated.
- **Every new or updated page bumps `updated`** to the current UTC timestamp.
- **Links between pages use `[[slug]]` wiki-link syntax** (no extension, no
  path). Slugs are the filename stem.
- **Bidirectional references are grep-verifiable**: if source `foo` mentions
  entity `bar`, then `wiki/entities/bar.md` must contain `[[foo]]` and
  `wiki/sources/foo.md` must contain `[[bar]]`.

## Page types

| Type       | Directory          | Purpose                                  |
|------------|--------------------|------------------------------------------|
| `source`   | `wiki/sources/`    | One per ingested raw document            |
| `entity`   | `wiki/entities/`   | Named thing (tool, person, product)      |
| `concept`  | `wiki/concepts/`   | Abstract idea or principle               |
| `strategy` | `wiki/strategies/` | Playbook / reusable approach             |
| `context`  | `wiki/context/`    | Agent-ready context pack                 |
| `index`    | `wiki/INDEX.md`    | Table of contents                        |
| `log`      | `wiki/LOG.md`      | Append-only audit trail                  |

## Required frontmatter keys

Every page under `wiki/` must carry these five keys:

- `name` — human-readable title (string)
- `type` — one of `concept`, `entity`, `source`, `strategy`, `index`, `log`
- `created` — ISO-8601 UTC timestamp, set once and never rewritten
- `updated` — ISO-8601 UTC timestamp, bumped on every write
- `sources` — list of source-id slugs that cite this page (may be empty)

## Slug rules

- Lowercase, non-alphanumeric runs collapse to a single `-`.
- Strip leading/trailing `-`.
- On collision, append `-2`, `-3`, … (never a random hash).
- Slugs are deterministic: the same input always produces the same slug.

## Invariants

- **I-1** — `raw/` is immutable after the initial source copy.
- **I-2** — Slugs are deterministic and collision-suffixed `-2`, `-3`, ….
- **I-3** — Every wiki page has all five required frontmatter keys.

## What lives elsewhere

- Atomicity, rollback, and crash-safety are a future milestone. M1 is
  intentionally non-atomic — partial state on interruption is acceptable.
- QMD integration, lint checks, and query tooling are future milestones.
