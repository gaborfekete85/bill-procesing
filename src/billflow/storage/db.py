"""Bill storage in Postgres. Tables are created on first use."""

import json
from collections.abc import Callable
from typing import Any, Literal, Protocol

import psycopg
from psycopg.rows import class_row, dict_row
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
# A bill waits for review until a person approves or rejects it.
ADD_REVIEW_COLUMNS = """
ALTER TABLE bills
    ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'review',
    ADD COLUMN IF NOT EXISTS exported_at timestamptz
"""
COLUMNS = (
    "vendor, invoice_number, issue_date, due_date, amount, currency, iban, payment_reference, "
    "creditor, sources"
)


Status = Literal["review", "approved", "rejected"]


def _numbered(rows: list[dict[str, Any]]) -> dict[int, StoredBill]:
    return {row.pop("id"): StoredBill(**row) for row in sorted(rows, key=lambda row: row["id"])}


class BillRepository(Protocol):
    def save(self, bill: StoredBill) -> int:
        """The new bill's id."""
        ...

    def list_bills(self) -> list[StoredBill]: ...

    def save_message(self, message: Message) -> None: ...

    def list_messages(self) -> list[Message]: ...

    def bills_with_status(self, status: Status) -> dict[int, StoredBill]:
        """The bills in that state by their id, oldest first."""
        ...

    def approve(self, bill_id: int, bill: StoredBill) -> bool:
        """Store the reviewed values. False when the bill is not awaiting review."""
        ...

    def reject(self, bill_id: int) -> bool:
        """False when the bill is not awaiting review."""
        ...

    def export(self, write: Callable[[list[StoredBill]], None]) -> int:
        """Pass the approved, not yet exported bills to `write` and mark them exported.

        Nothing is marked when `write` raises. Returns how many bills were written.
        """
        ...


class PostgresBillRepository:
    def __init__(self, url: str) -> None:
        self._url = url
        with psycopg.connect(url) as connection:
            connection.execute(CREATE_TABLE)
            connection.execute(ADD_SOURCE_COLUMNS)
            connection.execute(ADD_REVIEW_COLUMNS)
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

    def save(self, bill: StoredBill) -> int:
        with psycopg.connect(self._url) as connection:
            cursor = connection.execute(
                f"INSERT INTO bills ({COLUMNS}) VALUES (%(vendor)s, %(invoice_number)s, "
                "%(issue_date)s, %(due_date)s, %(amount)s, %(currency)s, %(iban)s, "
                "%(payment_reference)s, %(creditor)s, %(sources)s) RETURNING id",
                bill.model_dump() | {"sources": Jsonb(bill.sources)},
            )
            row = cursor.fetchone()
            assert row is not None
            return int(row[0])

    def list_bills(self) -> list[StoredBill]:
        with psycopg.connect(self._url) as connection:
            cursor = connection.cursor(row_factory=class_row(StoredBill))
            return cursor.execute(f"SELECT {COLUMNS} FROM bills ORDER BY id").fetchall()

    def bills_with_status(self, status: Status) -> dict[int, StoredBill]:
        with psycopg.connect(self._url) as connection:
            cursor = connection.cursor(row_factory=dict_row)
            query = f"SELECT id, {COLUMNS} FROM bills WHERE status = %s"
            return _numbered(cursor.execute(query, [status]).fetchall())

    def approve(self, bill_id: int, bill: StoredBill) -> bool:
        assignments = ", ".join(f"{name} = %({name})s" for name in COLUMNS.split(", "))
        with psycopg.connect(self._url) as connection:
            cursor = connection.execute(
                f"UPDATE bills SET {assignments}, status = 'approved' "
                "WHERE id = %(id)s AND status = 'review'",
                bill.model_dump() | {"sources": Jsonb(bill.sources), "id": bill_id},
            )
            return cursor.rowcount == 1

    def reject(self, bill_id: int) -> bool:
        with psycopg.connect(self._url) as connection:
            cursor = connection.execute(
                "UPDATE bills SET status = 'rejected' WHERE id = %s AND status = 'review'",
                [bill_id],
            )
            return cursor.rowcount == 1

    def export(self, write: Callable[[list[StoredBill]], None]) -> int:
        # One transaction: a failed write rolls the marks back, and a second export running
        # at the same time waits for these rows and then skips them.
        with psycopg.connect(self._url) as connection:
            cursor = connection.cursor(row_factory=dict_row)
            rows = cursor.execute(
                "UPDATE bills SET exported_at = now() "
                "WHERE status = 'approved' AND exported_at IS NULL "
                f"RETURNING id, {COLUMNS}"
            ).fetchall()
            if rows:
                write(list(_numbered(rows).values()))
            return len(rows)
