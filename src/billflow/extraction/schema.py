"""The typed bill: the one schema the model fills and everything after it reads."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class Bill(BaseModel):
    vendor: str
    invoice_number: str
    issue_date: date
    due_date: date
    amount: Decimal
    currency: str
    iban: str
    payment_reference: str


Source = Literal["qr", "llm"]


class StoredBill(Bill):
    """A bill as it is stored: which reader filled each field, and the QR creditor."""

    creditor: str | None = None  # only the QR code provides it
    sources: dict[str, Source]
