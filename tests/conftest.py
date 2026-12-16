from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from billflow.extraction.schema import Bill

SAMPLE_EML = Path(__file__).parent / "fixtures" / "sample_bill.eml"
SAMPLE_BILL = Bill(
    vendor="Muster Energie AG",
    invoice_number="INV-2026-0042",
    issue_date=date(2026, 12, 1),
    due_date=date(2026, 12, 31),
    amount=Decimal("184.35"),
    currency="CHF",
    iban="CH9300762011623852957",
    payment_reference="RF18539007547034",
)


class StubExtractor:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def extract(self, text: str) -> Bill:
        self.texts.append(text)
        return SAMPLE_BILL


class MemoryRepository:
    def __init__(self) -> None:
        self.bills: list[Bill] = []

    def save(self, bill: Bill) -> None:
        self.bills.append(bill)

    def list_bills(self) -> list[Bill]:
        return self.bills


@pytest.fixture
def extractor() -> StubExtractor:
    return StubExtractor()


@pytest.fixture
def repository() -> MemoryRepository:
    return MemoryRepository()
