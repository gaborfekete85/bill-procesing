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


Label = Literal["bill", "payment_reminder", "receipt", "credit_note", "not_a_bill"]
Language = Literal["de", "fr", "it", "en"]


class Classification(BaseModel):
    """What the classifier answers about a message."""

    label: Label
    language: Language


class Message(Classification):
    """A message as it is stored: every one of them, whatever its label."""

    sender: str
    subject: str


Source = Literal["qr", "llm", "human"]


class StoredBill(Bill):
    """A bill as it is stored: who filled each field, and the QR creditor."""

    creditor: str | None = None  # only the QR code provides it
    sources: dict[str, Source]
