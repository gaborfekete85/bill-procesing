"""The typed bill: the one schema the model fills and everything after it reads."""

from datetime import date
from decimal import Decimal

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
