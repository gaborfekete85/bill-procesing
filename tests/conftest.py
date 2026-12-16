from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from billflow.extraction.schema import Bill, StoredBill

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


def stored(bill: Bill) -> StoredBill:
    """The bill as it is stored when the model filled every field."""
    return StoredBill(**bill.model_dump(), sources=dict.fromkeys(Bill.model_fields, "llm"))


class StubExtractor:
    def __init__(self) -> None:
        self.texts: list[str] = []
        self.asked: list[set[str]] = []

    def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
        self.texts.append(text)
        self.asked.append(set(schema.model_fields))
        return schema.model_validate(SAMPLE_BILL.model_dump(include=set(schema.model_fields)))


class StubClassifier:
    def __init__(self, label: str = "bill", language: str = "en") -> None:
        self.answer = {"label": label, "language": language}
        self.texts: list[str] = []

    def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
        self.texts.append(text)
        return schema.model_validate(self.answer)


class MemoryRepository:
    def __init__(self) -> None:
        self.bills: list[StoredBill] = []
        self.messages: list[Any] = []

    def save_message(self, message: Any) -> None:
        self.messages.append(message)

    def list_messages(self) -> list[Any]:
        return self.messages

    def save(self, bill: StoredBill) -> None:
        self.bills.append(bill)

    def list_bills(self) -> list[StoredBill]:
        return self.bills


@pytest.fixture
def extractor() -> StubExtractor:
    return StubExtractor()


@pytest.fixture
def classifier() -> StubClassifier:
    return StubClassifier()


@pytest.fixture
def repository() -> MemoryRepository:
    return MemoryRepository()
