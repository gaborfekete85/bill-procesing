"""Bill storage. One table, created on first use."""

from typing import Protocol

import psycopg
from psycopg.rows import class_row

from billflow.extraction.schema import Bill

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS bills (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vendor text NOT NULL,
    invoice_number text NOT NULL,
    issue_date date NOT NULL,
    due_date date NOT NULL,
    amount numeric NOT NULL,
    currency text NOT NULL,
    iban text NOT NULL,
    payment_reference text NOT NULL
)
"""
COLUMNS = "vendor, invoice_number, issue_date, due_date, amount, currency, iban, payment_reference"


class BillRepository(Protocol):
    def save(self, bill: Bill) -> None: ...

    def list_bills(self) -> list[Bill]: ...


class PostgresBillRepository:
    def __init__(self, url: str) -> None:
        self._url = url
        with psycopg.connect(url) as connection:
            connection.execute(CREATE_TABLE)

    def save(self, bill: Bill) -> None:
        with psycopg.connect(self._url) as connection:
            connection.execute(
                f"INSERT INTO bills ({COLUMNS}) VALUES (%(vendor)s, %(invoice_number)s, "
                "%(issue_date)s, %(due_date)s, %(amount)s, %(currency)s, %(iban)s, "
                "%(payment_reference)s)",
                bill.model_dump(),
            )

    def list_bills(self) -> list[Bill]:
        with psycopg.connect(self._url) as connection:
            cursor = connection.cursor(row_factory=class_row(Bill))
            return cursor.execute(f"SELECT {COLUMNS} FROM bills ORDER BY id").fetchall()
