"""Bill storage. One table, created on first use."""

import json
from typing import Protocol

import psycopg
from psycopg.rows import class_row
from psycopg.types.json import Jsonb

from billflow.extraction.schema import Bill, Message, StoredBill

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
CREATE_MESSAGES = """
CREATE TABLE IF NOT EXISTS messages (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sender text NOT NULL,
    subject text NOT NULL,
    label text NOT NULL,
    language text NOT NULL
)
"""
# Rows stored before these columns existed were filled by the model alone.
ADD_SOURCE_COLUMNS = f"""
ALTER TABLE bills
    ADD COLUMN IF NOT EXISTS creditor text,
    ADD COLUMN IF NOT EXISTS sources jsonb NOT NULL
        DEFAULT '{json.dumps(dict.fromkeys(Bill.model_fields, "llm"))}'
"""
COLUMNS = (
    "vendor, invoice_number, issue_date, due_date, amount, currency, iban, payment_reference, "
    "creditor, sources"
)


class BillRepository(Protocol):
    def save(self, bill: StoredBill) -> None: ...

    def list_bills(self) -> list[StoredBill]: ...

    def save_message(self, message: Message) -> None: ...

    def list_messages(self) -> list[Message]: ...


class PostgresBillRepository:
    def __init__(self, url: str) -> None:
        self._url = url
        with psycopg.connect(url) as connection:
            connection.execute(CREATE_TABLE)
            connection.execute(ADD_SOURCE_COLUMNS)
            connection.execute(CREATE_MESSAGES)

    def save_message(self, message: Message) -> None:
        with psycopg.connect(self._url) as connection:
            connection.execute(
                "INSERT INTO messages (sender, subject, label, language) "
                "VALUES (%(sender)s, %(subject)s, %(label)s, %(language)s)",
                message.model_dump(),
            )

    def list_messages(self) -> list[Message]:
        with psycopg.connect(self._url) as connection:
            cursor = connection.cursor(row_factory=class_row(Message))
            return cursor.execute(
                "SELECT sender, subject, label, language FROM messages ORDER BY id"
            ).fetchall()

    def save(self, bill: StoredBill) -> None:
        with psycopg.connect(self._url) as connection:
            connection.execute(
                f"INSERT INTO bills ({COLUMNS}) VALUES (%(vendor)s, %(invoice_number)s, "
                "%(issue_date)s, %(due_date)s, %(amount)s, %(currency)s, %(iban)s, "
                "%(payment_reference)s, %(creditor)s, %(sources)s)",
                bill.model_dump() | {"sources": Jsonb(bill.sources)},
            )

    def list_bills(self) -> list[StoredBill]:
        with psycopg.connect(self._url) as connection:
            cursor = connection.cursor(row_factory=class_row(StoredBill))
            return cursor.execute(f"SELECT {COLUMNS} FROM bills ORDER BY id").fetchall()
