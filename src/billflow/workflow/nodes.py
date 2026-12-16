"""The pipeline's steps. Each takes the state and returns only what it adds."""

from pathlib import Path
from typing import Any, Literal, TypedDict

from pydantic import create_model

from billflow.documents.email import email_text, headers
from billflow.documents.qr import QrBill, read_qr_bill
from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import Bill, Classification, Message, Source, StoredBill
from billflow.storage.db import BillRepository


class State(TypedDict, total=False):
    path: Path
    text: str
    sender: str
    subject: str
    message: Message
    qr: QrBill | None
    bill: StoredBill


def load(state: State) -> State:
    sender, subject = headers(state["path"])
    return {"text": email_text(state["path"]), "sender": sender, "subject": subject}


def classify(state: State, classifier: Extractor, repository: BillRepository) -> State:
    """Label the message and store it, so that closed messages are kept too."""
    text = f"Subject: {state['subject']}\n\n{state['text']}"
    answer = classifier.extract(text, Classification)
    message = Message(**answer.model_dump(), sender=state["sender"], subject=state["subject"])
    repository.save_message(message)
    return {"message": message}


def route(state: State) -> Literal["payable", "closed"]:
    """Receipts, credit notes and everything else are closed without extraction."""
    return "payable" if state["message"].label in ("bill", "payment_reminder") else "closed"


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
