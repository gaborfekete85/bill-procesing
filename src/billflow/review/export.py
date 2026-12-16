"""Write the payables that have not been exported yet to a CSV file."""

import csv
from datetime import datetime
from pathlib import Path

from billflow.extraction.schema import Bill, StoredBill
from billflow.logs import event
from billflow.storage.db import BillRepository
from billflow.telemetry import span

COLUMNS = (*Bill.model_fields, "creditor")


def _cell(value: object) -> str:
    """Text from an email must not run as a formula when the file is opened in a spreadsheet."""
    if value is None:
        return ""
    text = str(value)
    if isinstance(value, str) and text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{text}"
    return text


def export_payables(repository: BillRepository, directory: Path) -> tuple[Path, int] | None:
    """The new file and how many bills it holds, or None when there was nothing to export."""
    path = directory / f"payables-{datetime.now():%Y%m%d-%H%M%S-%f}.csv"

    def write(bills: list[StoredBill]) -> None:
        directory.mkdir(exist_ok=True)
        # The byte order mark makes Excel read the file as UTF-8.
        with path.open("x", newline="", encoding="utf-8-sig") as file:
            rows = csv.writer(file)
            rows.writerow(COLUMNS)
            rows.writerows([_cell(getattr(bill, name)) for name in COLUMNS] for bill in bills)

    with span("payables.export"):
        count = repository.export(write)
        if count:
            event("payables.exported", count=count, file=path.name)
    return (path, count) if count else None
