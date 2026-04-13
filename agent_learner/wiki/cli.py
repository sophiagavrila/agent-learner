from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agent_learner.wiki.ingest import ingest_source
from agent_learner.wiki.layout import init_wiki


def cmd_init(args: argparse.Namespace) -> int:
    paths = init_wiki(args.path)
    print(f"Initialized wiki at: {paths.root}")
    print(f"  raw/:        {paths.raw}")
    print(f"  wiki/:       {paths.wiki}")
    print(f"  CLAUDE.md:   {paths.schema}")
    print(f"  INDEX.md:    {paths.index}")
    print(f"  LOG.md:      {paths.log}")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    source_path = Path(args.source)
    if not source_path.exists():
        print(f"Source file not found: {source_path}", file=sys.stderr)
        return 2

    result = ingest_source(source_path, wiki_root=args.wiki)
    print(f"Ingested: {result.source_id}")
    print(f"  source_page: {result.source_page}")
    print(f"  created:     {len(result.created)}")
    for p in result.created:
        print(f"    + {p}")
    print(f"  updated:     {len(result.updated)}")
    for p in result.updated:
        print(f"    ~ {p}")
    print(f"  index_line:  {result.index_line}")
    print(f"  log_line:    {result.log_line}")
    return 0


def build_wiki_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-learner wiki",
        description="Karpathy-style knowledge wiki commands.",
    )
    subparsers = parser.add_subparsers(dest="wiki_cmd", required=True)

    p_init = subparsers.add_parser(
        "init",
        help="Initialize a new wiki scaffold at the given path.",
    )
    p_init.add_argument("path", help="Target wiki root directory")
    p_init.set_defaults(func=cmd_init)

    p_ingest = subparsers.add_parser(
        "ingest",
        help="Ingest a source file into the wiki.",
    )
    p_ingest.add_argument("source", help="Path to the source file to ingest")
    p_ingest.add_argument(
        "--wiki",
        required=True,
        help="Wiki root directory (created if missing)",
    )
    p_ingest.set_defaults(func=cmd_ingest)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_wiki_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
