from __future__ import annotations

import argparse
import os
import shutil
import sys

from agent_learner.sources import detect_source_type, ingest


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-learner",
        description=(
            "Ingest knowledge from any source, distill into agent-ready formats.\n"
            "\n"
            "Subcommands:\n"
            "  wiki init <path>                  Scaffold a knowledge wiki\n"
            "  wiki ingest <src> --wiki <path>   Ingest a source into the wiki\n"
            "\n"
            "Run `agent-learner wiki --help` for the full wiki subcommand tree."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("source", help="YouTube URL, web URL, or local file path")
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output file path (default: stdout)",
    )
    parser.add_argument(
        "--format", "-f",
        choices=["knowledge", "rules", "memory", "raw"],
        default="knowledge",
        dest="output_format",
        help="Output format (default: knowledge)",
    )
    parser.add_argument(
        "--distill",
        action="store_true",
        default=True,
        help="Distill content using Claude API (default: True)",
    )
    parser.add_argument(
        "--no-distill",
        action="store_true",
        help="Skip distillation, output structured raw content",
    )
    parser.add_argument(
        "--languages", "-l",
        default="en",
        help="Preferred transcript languages for YouTube (default: en)",
    )
    return parser


def main() -> None:
    # Route `agent-learner wiki ...` to the wiki subpackage before the legacy
    # parser runs, so we don't have to touch any existing argument.
    if len(sys.argv) > 1 and sys.argv[1] == "wiki":
        from agent_learner.wiki.cli import main as wiki_main

        sys.exit(wiki_main(sys.argv[2:]))

    if len(sys.argv) > 1 and sys.argv[1] in {"learn", "recall"}:
        from agent_learner.learn_cli import main as learn_main

        sys.exit(learn_main(sys.argv[1:]))

    parser = _build_parser()
    args = parser.parse_args()

    if args.no_distill:
        args.distill = False

    source_type = detect_source_type(args.source)
    print(f"Detected source: {source_type.value}", file=sys.stderr)

    # Step 1: Ingest
    print("Ingesting content...", file=sys.stderr)
    try:
        ingested = ingest(args.source)
    except Exception as exc:
        print(f"Error ingesting: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Ingested: {ingested.title} ({len(ingested.content):,} chars)", file=sys.stderr)

    # Step 2: Distill or format raw
    if args.distill and args.output_format != "raw":
        has_api_key = os.environ.get("ANTHROPIC_API_KEY")
        has_claude_cli = shutil.which("claude")
        if not has_api_key and not has_claude_cli:
            print(
                "No Anthropic credentials and no claude CLI found.\n"
                "Falling back to raw output.\n"
                "Set ANTHROPIC_API_KEY or install Claude Code.",
                file=sys.stderr,
            )
            args.output_format = "raw"

    if args.output_format == "raw" or not args.distill:
        from agent_learner.output import format_raw_content

        output = format_raw_content(
            title=ingested.title,
            source_url=ingested.source_url,
            source_type=ingested.source_type.value,
            content=ingested.content,
        )
    else:
        from agent_learner.distill import distill
        from agent_learner.output import (
            format_as_memory,
            format_as_rules,
            format_knowledge_card,
        )

        print("Distilling knowledge via Claude...", file=sys.stderr)
        try:
            knowledge = distill(
                title=ingested.title,
                content=ingested.content,
                source_url=ingested.source_url,
                source_type=ingested.source_type.value,
            )
        except Exception as exc:
            print(f"Error distilling: {exc}", file=sys.stderr)
            sys.exit(1)

        print(
            f"Extracted {len(knowledge.principles)} principles, "
            f"{len(knowledge.patterns)} patterns, "
            f"{len(knowledge.anti_patterns)} anti-patterns",
            file=sys.stderr,
        )

        if args.output_format == "knowledge":
            output = format_knowledge_card(knowledge)
        elif args.output_format == "rules":
            output = format_as_rules(knowledge)
        elif args.output_format == "memory":
            output = format_as_memory(knowledge)
        else:
            output = format_knowledge_card(knowledge)

    # Step 3: Output
    if args.output:
        os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Output written to: {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(output)

    print(f"Done: {ingested.title}", file=sys.stderr)
