"""Command-line interface for Copyfit."""

import argparse
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

from copyfit.config import load_plan
from copyfit.report import write_bundle
from copyfit.service import assess


def main(argv: Sequence[str] | None = None) -> int:
    """Validate or build an offline review from a declared copy plan."""
    parser = argparse.ArgumentParser(prog="copyfit")
    subcommands = parser.add_subparsers(dest="command", required=True)
    check_parser = subcommands.add_parser("check", help="validate declared copy and limits")
    check_parser.add_argument("plan", type=Path)
    build_parser = subcommands.add_parser("build", help="write a declared copy review bundle")
    build_parser.add_argument("plan", type=Path)
    build_parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args(argv)

    try:
        plan = load_plan(arguments.plan)
    except (KeyError, OSError, TypeError, ValueError, tomllib.TOMLDecodeError) as error:
        print(f"copyfit: invalid plan: {error}", file=sys.stderr)
        return 1

    assessment = assess(plan)
    print(f"status: {assessment.status}")
    if assessment.over_limit_entry_ids:
        print(f"over declared limits: {', '.join(assessment.over_limit_entry_ids)}")
    if assessment.empty_entry_ids:
        print(f"blank declared copy: {', '.join(assessment.empty_entry_ids)}")
    if assessment.unresolved_entry_ids:
        print(f"unresolved declared entries: {', '.join(assessment.unresolved_entry_ids)}")
    if arguments.command == "build":
        try:
            write_bundle(plan, assessment, arguments.output)
        except (FileExistsError, OSError) as error:
            print(f"copyfit: could not write review bundle: {error}", file=sys.stderr)
            return 1
        print(f"wrote review bundle: {arguments.output.name}")
    return 0 if assessment.status == "declared" else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
