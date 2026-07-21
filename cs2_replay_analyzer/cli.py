"""
CLI entry point for CS2 demo analysis.

Usage:
    python -m cs2_replay_analyzer <demo_file> [options]

Examples:
    # Full parse, output to stdout
    python -m cs2_replay_analyzer match.dem

    # Sample every 64 ticks (~1/sec for 64-tick demos), save to file
    python -m cs2_replay_analyzer match.dem --tick-interval 64 --output result.json

    # Only extract data for specific players
    python -m cs2_replay_analyzer match.dem --players 76561198012345678

    # Print summary only
    python -m cs2_replay_analyzer match.dem --summary
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .parser import CS2DemoParser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="cs2_replay_analyzer",
        description="Extract structured data from CS2 .dem files for AI coaching analysis.",
    )
    parser.add_argument(
        "demo",
        type=Path,
        help="Path to the .dem file to analyze",
    )
    parser.add_argument(
        "--tick-interval", "-t",
        type=int,
        default=None,
        help="Sample every N-th tick (default: all ticks). "
             "64 = ~1 snapshot/sec for 64-tick demos.",
    )
    parser.add_argument(
        "--players", "-p",
        type=int,
        nargs="+",
        default=None,
        help="Only extract data for these Steam IDs",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=None,
        help="Write JSON output to file (default: stdout)",
    )
    parser.add_argument(
        "--summary", "-s",
        action="store_true",
        help="Print summary only, not full data",
    )
    parser.add_argument(
        "--list-events",
        action="store_true",
        help="List available game events in the demo and exit",
    )
    parser.add_argument(
        "--list-fields",
        action="store_true",
        help="List available player fields in the demo and exit",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args(argv)

    # Setup logging
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    # Validate input
    if not args.demo.exists():
        print(f"Error: File not found: {args.demo}", file=sys.stderr)
        return 1

    try:
        cs2 = CS2DemoParser(args.demo)
    except Exception as e:
        print(f"Error: Failed to initialize parser: {e}", file=sys.stderr)
        return 1

    # Handle info-only commands
    if args.list_events:
        events = cs2.list_available_events()
        print(f"Available events ({len(events)}):")
        for ev in sorted(events):
            print(f"  - {ev}")
        return 0

    if args.list_fields:
        fields = cs2.list_available_fields()
        print(f"Available fields ({len(fields)}):")
        for f in sorted(fields):
            print(f"  - {f}")
        return 0

    # Parse the demo
    result = cs2.parse(
        tick_interval=args.tick_interval,
        player_steamids=args.players,
    )

    # Output
    if args.summary:
        summary = result.summary()
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        output_json = result.to_json(indent=2)
        if args.output:
            args.output.write_text(output_json, encoding="utf-8")
            print(f"Output written to: {args.output}", file=sys.stderr)
        else:
            print(output_json)

    return 0


if __name__ == "__main__":
    sys.exit(main())
