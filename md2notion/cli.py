"""Command-line interface for md2notion."""

from __future__ import annotations

import argparse
import json
import sys

from md2notion import convert, to_jsonb


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert Markdown to BlockNote-compatible JSON blocks."
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Markdown file path. Reads from stdin if omitted.",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output JSON file path. Prints to stdout if omitted.",
    )
    parser.add_argument(
        "--jsonb",
        action="store_true",
        help="Output compact JSON suitable for PostgreSQL jsonb columns.",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indentation (default: 2). Ignored with --jsonb.",
    )
    args = parser.parse_args()

    if args.input:
        with open(args.input, encoding="utf-8") as f:
            markdown = f.read()
    elif not sys.stdin.isatty():
        markdown = sys.stdin.read()
    else:
        parser.error("Provide a markdown file or pipe markdown via stdin.")

    blocks = convert(markdown)
    if args.jsonb:
        output = to_jsonb(blocks)
    else:
        output = json.dumps(blocks, indent=args.indent, ensure_ascii=False)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
            f.write("\n")
    else:
        print(output)


if __name__ == "__main__":
    main()
