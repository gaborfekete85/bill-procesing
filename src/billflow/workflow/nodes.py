"""The pipeline's steps. Each takes the state and returns only what it adds."""

from pathlib import Path
from typing import TypedDict

from billflow.documents.email import email_text
from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import Bill
from billflow.storage.db import BillRepository


class State(TypedDict, total=False):
    path: Path
    text: str
    bill: Bill


def load(state: State) -> State:
    return {"text": email_text(state["path"])}


def extract(state: State, extractor: Extractor) -> State:
    return {"bill": extractor.extract(state["text"])}


def save(state: State, repository: BillRepository) -> State:
    repository.save(state["bill"])
    return {}
