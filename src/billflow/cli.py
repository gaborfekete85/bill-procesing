"""Command-line entry point. Subcommands arrive ticket by ticket (process, poll, bills, ...)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import anthropic
import uvicorn

from billflow import __version__, logs, telemetry
from billflow.extraction.anthropic_adapter import (
    CLASSIFY_MODEL,
    CLASSIFY_PROMPT,
    AnthropicExtractor,
)
from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import StoredBill
from billflow.review.export import export_payables
from billflow.review.web import create_app
from billflow.storage.db import BillRepository, PostgresBillRepository
from billflow.workflow.graph import process_email


def open_repository() -> BillRepository:
    return PostgresBillRepository(os.environ["DATABASE_URL"])


def open_client() -> anthropic.Anthropic:
    # max_retries=0: retry policy arrives with its own ticket.
    return anthropic.Anthropic(api_key=os.environ["LLM_API_KEY"], max_retries=0)


def open_extractor() -> Extractor:
    return AnthropicExtractor(open_client())


def open_classifier() -> Extractor:
    model = os.environ.get("CLASSIFY_MODEL") or CLASSIFY_MODEL
    return AnthropicExtractor(open_client(), model, CLASSIFY_PROMPT)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="billflow", description=__doc__)
    parser.add_argument("--version", action="version", version=f"billflow {__version__}")
    commands = parser.add_subparsers(dest="command")
    process = commands.add_parser("process", help="label a saved email and store its bill")
    process.add_argument("file", type=Path, help="path to an .eml file")
    bills = commands.add_parser("bills", help="work with stored bills")
    bills.add_subparsers(dest="bills_command", required=True).add_parser("list")
    messages = commands.add_parser("messages", help="work with processed messages")
    messages.add_subparsers(dest="messages_command", required=True).add_parser("list")
    commands.add_parser("review", help="serve the review page on http://127.0.0.1:8000")
    commands.add_parser("export", help="write new approved bills to a CSV file in exports/")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logs.configure(os.environ.get("LOG_LEVEL") or "INFO")
    if args.command is None:
        parser.print_help()
        return 0
    telemetry.configure()
    try:
        _run(args)
    finally:
        telemetry.shutdown()  # sends the buffered spans and logs
    return 0


def _run(args: argparse.Namespace) -> None:
    if args.command == "process":
        result = process_email(args.file, open_extractor(), open_repository(), open_classifier())
        if isinstance(result, StoredBill):
            print(f"Stored bill {result.invoice_number} from {result.vendor}")
        else:
            print(f"Closed message: {result.label} ({result.language}), no bill stored")
    elif args.command == "messages":
        for message in open_repository().list_messages():
            print(f"{message.label} | {message.language} | {message.sender} | {message.subject}")
    elif args.command == "bills":
        for bill in open_repository().list_bills():
            line = f"{bill.vendor} | {bill.amount} {bill.currency} | due {bill.due_date}"
            line += f" | {bill.iban}"
            from_qr = [name for name in type(bill).model_fields if bill.sources.get(name) == "qr"]
            if from_qr:
                line += f" | ref {bill.payment_reference} | creditor {bill.creditor}"
                line += f" | from qr: {', '.join(from_qr)}"
            print(line)
    elif args.command == "review":
        # Loopback only: the page has no login.
        uvicorn.run(create_app(open_repository()), host="127.0.0.1", port=8000)
    elif args.command == "export":
        exported = export_payables(open_repository(), Path("exports"))
        if exported:
            print(f"Exported {exported[1]} bill(s) to {exported[0]}")
        else:
            print("Nothing to export")


if __name__ == "__main__":
    raise SystemExit(main())
