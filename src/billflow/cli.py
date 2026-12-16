"""Command-line entry point. Subcommands arrive ticket by ticket (process, poll, bills, ...)."""

from __future__ import annotations

import argparse

from billflow import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="billflow", description=__doc__)
    parser.add_argument("--version", action="version", version=f"billflow {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
