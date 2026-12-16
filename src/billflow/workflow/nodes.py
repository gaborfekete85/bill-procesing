"""The pipeline's steps. Each takes the state and returns only what it adds."""

from pathlib import Path
from typing import Any, TypedDict

from pydantic import create_model

from billflow.documents.email import email_text
from billflow.documents.qr import QrBill, read_qr_bill
from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import Bill, Source, StoredBill
from billflow.storage.db import BillRepository


class State(TypedDict, total=False):
    path: Path
    text: str
    qr: QrBill | None
    bill: StoredBill


def load(state: State) -> State:
    return {"text": email_text(state["path"])}


def decode_qr(state: State) -> State:
    return {"qr": read_qr_bill(state["path"])}


def extract(state: State, extractor: Extractor) -> State:
    """The model is asked only for the fields the QR code did not provide."""
    qr = state.get("qr")
    known = qr.model_dump(exclude_none=True) if qr else {}
    schema: type[Any] = Bill
    if qr:
        missing: dict[str, Any] = {
            name: (field.annotation, field)
            for name, field in Bill.model_fields.items()
            if name not in known
        }
        schema = create_model("RemainingFields", **missing)
    read = extractor.extract(state["text"], schema).model_dump()
    sources: dict[str, Source] = {name: "llm" for name in read}
    sources.update({name: "qr" for name in known})
    return {"bill": StoredBill(**read, **known, sources=sources)}


def save(state: State, repository: BillRepository) -> State:
    repository.save(state["bill"])
    return {}
