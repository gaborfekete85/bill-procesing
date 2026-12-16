"""The pipeline's steps. Each takes the state and returns only what it adds."""

import hashlib
import logging
from collections.abc import Callable
from email.utils import parseaddr
from functools import wraps
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

from pydantic import create_model

from billflow.documents.email import email_text, headers
from billflow.documents.qr import QrBill, read_qr_bill
from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import Bill, Classification, Message, Source, StoredBill
from billflow.logs import event
from billflow.storage.db import BillRepository
from billflow.telemetry import span


class State(TypedDict, total=False):
    path: Path
    message_id: int
    text: str
    sender: str
    subject: str
    message: Message
    qr: QrBill | None
    bill: StoredBill


def step[Node: Callable[..., State]](node: Node) -> Node:
    """Log that the node started, and if it fails, which error type stopped it."""

    @wraps(node)
    def logged(state: State, *args: Any, **kwargs: Any) -> State:
        ids: dict[str, object] = {"node": node.__name__, "message_id": state.get("message_id")}
        event("node.started", logging.DEBUG, **ids)
        try:
            return node(state, *args, **kwargs)
        except Exception as error:
            # The type only: an error's text can quote the email it was reading.
            event("node.failed", logging.ERROR, **ids, error=type(error).__name__)
            raise

    traced = span(f"node.{node.__name__}")(logged)  # its log lines are inside the span
    return cast(Node, traced)  # the graph reads each node's own signature


@step
def load(state: State) -> State:
    sender, subject = headers(state["path"])
    # The same file always gets the same id, and the id says nothing about its content.
    message_id = int.from_bytes(hashlib.sha256(state["path"].read_bytes()).digest()[:6])
    text = email_text(state["path"])
    address = parseaddr(sender)[1]
    event("message.received", node="load", message_id=message_id, sender=address)
    return {"message_id": message_id, "text": text, "sender": sender, "subject": subject}


@step
def classify(state: State, classifier: Extractor, repository: BillRepository) -> State:
    """Label the message and store it, so that closed messages are kept too."""
    text = f"Subject: {state['subject']}\n\n{state['text']}"
    answer = classifier.extract(text, Classification)
    message = Message(**answer.model_dump(), sender=state["sender"], subject=state["subject"])
    repository.save_message(message)
    event(
        "message.classified",
        node="classify",
        message_id=state.get("message_id"),
        label=message.label,
        language=message.language,
    )
    return {"message": message}


def route(state: State) -> Literal["payable", "closed"]:
    """Receipts, credit notes and everything else are closed without extraction."""
    return "payable" if state["message"].label in ("bill", "payment_reminder") else "closed"


@step
def decode_qr(state: State) -> State:
    qr = read_qr_bill(state["path"])
    event("qr.decoded", node="decode_qr", message_id=state.get("message_id"), found=qr is not None)
    return {"qr": qr}


@step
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
    event(
        "extraction.requested",
        logging.DEBUG,
        node="extract",
        message_id=state.get("message_id"),
        fields=list(schema.model_fields),
    )
    read = extractor.extract(state["text"], schema).model_dump()
    sources: dict[str, Source] = {name: "llm" for name in read}
    sources.update({name: "qr" for name in known})
    bill = StoredBill(**read, **known, sources=sources)
    event(
        "extraction.completed",
        node="extract",
        message_id=state.get("message_id"),
        iban=bill.iban,
        from_qr=list(known),
    )
    return {"bill": bill}


@step
def save(state: State, repository: BillRepository) -> State:
    bill_id = repository.save(state["bill"])
    event("bill.saved", node="save", message_id=state.get("message_id"), bill_id=bill_id)
    return {}
