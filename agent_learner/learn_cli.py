from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agent_learner.learn import learn_source, recall_context


def build_parser(prog: str = "agent-learner") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Persist and recall agent-ready knowledge from URLs or files.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    learn = subparsers.add_parser(
        "learn",
        help="Ingest a source into the durable knowledge store.",
    )
    learn.add_argument("source", help="YouTube URL, web URL, or local file path")
    learn.add_argument(
        "--store",
        default=None,
        help="Knowledge store root (default: AGENT_LEARNER_HOME or ~/.agent-learner)",
    )
    learn.add_argument(
        "--no-ai",
        action="store_true",
        help="Force deterministic heuristic distillation instead of Claude/Anthropic.",
    )
    learn.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON for extensions and automation.",
    )
    learn.set_defaults(func=cmd_learn)

    recall = subparsers.add_parser(
        "recall",
        help="Recall latest or query-matching learned context packs.",
    )
    recall.add_argument("query", nargs="?", default="", help="Optional search query")
    recall.add_argument(
        "--store",
        default=None,
        help="Knowledge store root (default: AGENT_LEARNER_HOME or ~/.agent-learner)",
    )
    recall.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Maximum context packs to return (default: 3)",
    )
    recall.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON for extensions and automation.",
    )
    recall.set_defaults(func=cmd_recall)

    return parser


def _print_durability_hint(store: str, git_backed: bool) -> None:
    if git_backed:
        print(f"Git-backed learned store: {store}", file=sys.stderr)
        return
    print(
        "Learned store is local-only. For GitHub durability, set "
        "AGENT_LEARNER_HOME to a cloned Git repo or pass --store <git-backed-path>.",
        file=sys.stderr,
    )


def cmd_learn(args: argparse.Namespace) -> int:
    result = learn_source(
        args.source,
        store=Path(args.store).expanduser() if args.store else None,
        allow_ai=not args.no_ai,
    )

    if args.json:
        print(result.to_json())
        return 0

    print(f"Learned: {result.title}")
    print(f"  source_id:       {result.source_id}")
    print(f"  distillation:    {result.distillation_method}")
    print(f"  source_page:     {result.paths.source_page}")
    print(f"  raw_content:     {result.paths.raw}")
    print(f"  context_pack:    {result.paths.context_pack}")
    print(f"  latest_context:  {result.paths.latest_context}")
    _print_durability_hint(result.paths.store, result.git_backed_store)
    if result.distillation_method == "heuristic":
        print(
            "Used heuristic distillation because Claude/Anthropic access was unavailable or disabled.",
            file=sys.stderr,
        )
    return 0


def cmd_recall(args: argparse.Namespace) -> int:
    result = recall_context(
        args.query,
        store=Path(args.store).expanduser() if args.store else None,
        limit=args.limit,
    )

    if args.json:
        print(result.to_json())
        return 0

    if not result.matches:
        print("No learned context found.")
        return 0

    print("\n\n---\n\n".join(result.matches))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)
