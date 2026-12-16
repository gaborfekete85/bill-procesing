"""Command-line entry point. Subcommands arrive ticket by ticket (process, poll, bills, ...)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import anthropic

from billflow import __version__
from billflow.extraction.anthropic_adapter import AnthropicExtractor
from billflow.extraction.extractor import Extractor
from billflow.storage.db import BillRepository, PostgresBillRepository
from billflow.workflow.graph import process_email


def open_repository() -> BillRepository:
    return PostgresBillRepository(os.environ["DATABASE_URL"])


def open_extractor() -> Extractor:
    # max_retries=0: retry policy arrives with its own ticket.
    return AnthropicExtractor(anthropic.Anthropic(api_key=os.environ["LLM_API_KEY"], max_retries=0))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="billflow", description=__doc__)
    parser.add_argument("--version", action="version", version=f"billflow {__version__}")
    commands = parser.add_subparsers(dest="command")
    process = commands.add_parser("process", help="store the bill in a saved email")
    process.add_argument("file", type=Path, help="path to an .eml file")
    bills = commands.add_parser("bills", help="work with stored bills")
    bills.add_subparsers(dest="bills_command", required=True).add_parser("list")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "process":
        bill = process_email(args.file, open_extractor(), open_repository())
        print(f"Stored bill {bill.invoice_number} from {bill.vendor}")
    elif args.command == "bills":
        for bill in open_repository().list_bills():
            line = f"{bill.vendor} | {bill.amount} {bill.currency} | due {bill.due_date}"
            line += f" | {bill.iban}"
            from_qr = [name for name in type(bill).model_fields if bill.sources.get(name) == "qr"]
            if from_qr:
                line += f" | ref {bill.payment_reference} | creditor {bill.creditor}"
                line += f" | from qr: {', '.join(from_qr)}"
            print(line)
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
