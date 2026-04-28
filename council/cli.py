"""Command-line entry: `council write manuscript.docx --genre ...`"""
import argparse
import os
import sys
from pathlib import Path

from .config import CouncilConfig, COUNCIL_PERSONAS, SUPPORTED_GENRES
from .engine import run_council_sync


PERSONA_ALIASES = {
    "dev": "developmental_editor",
    "line": "line_editor",
    "continuity": "continuity_auditor",
    "heat": "heat_editor",
    "comedy": "comedy_editor",
    "humanizer": "humanizer",
    "ku": "ku_optimizer",
    "reader": "reader_advocate",
    "trope": "trope_tactician",
}


def resolve_persona_list(raw: str) -> list[str]:
    out = []
    for token in raw.split(","):
        t = token.strip().lower()
        out.append(PERSONA_ALIASES.get(t, t))
    return out


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="council",
        description="Run the writing council against a fiction manuscript.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    write = sub.add_parser("write", help="Run the council on a manuscript")
    write.add_argument("manuscript", type=Path, help="Path to .docx, .md, or .txt")
    write.add_argument(
        "--genre",
        required=True,
        choices=sorted(SUPPORTED_GENRES),
        help="Genre flag for persona calibration",
    )
    write.add_argument(
        "--personas",
        type=str,
        default=None,
        help="Comma-separated persona keys to include (default: all)",
    )
    write.add_argument(
        "--skip",
        type=str,
        default=None,
        help="Comma-separated persona keys to skip",
    )
    write.add_argument(
        "--out", type=Path, default=None, help="Output path for revision document"
    )
    write.add_argument(
        "--series-context",
        type=str,
        default=None,
        help="Series notes the council should be aware of",
    )
    write.add_argument(
        "--no-adversarial",
        action="store_true",
        help="Disable adversarial peer review (default is adversarial)",
    )
    write.add_argument("--json", action="store_true", help="Emit JSON output")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "write":
        if not args.manuscript.exists():
            print(f"error: manuscript not found: {args.manuscript}", file=sys.stderr)
            return 1

        personas = (
            resolve_persona_list(args.personas)
            if args.personas
            else list(COUNCIL_PERSONAS)
        )
        skip = resolve_persona_list(args.skip) if args.skip else []

        config = CouncilConfig(
            genre=args.genre,
            personas=personas,
            skip=skip,
            output_format="json" if args.json else "markdown",
            output_path=args.out,
            series_context=args.series_context,
            adversarial_reviews=not args.no_adversarial,
        )

        api_key = os.environ.get("ANTHROPIC_API_KEY")
        revision_doc = run_council_sync(args.manuscript, config, api_key=api_key)

        if not args.out:
            print(revision_doc)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
