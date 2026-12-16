"""Turn a saved email into the text the model reads: the body, then each PDF attachment."""

from collections.abc import Iterator
from email import message_from_bytes, policy
from email.message import EmailMessage
from pathlib import Path

import pymupdf


def _read(path: Path) -> EmailMessage:
    return message_from_bytes(path.read_bytes(), policy=policy.default)


def pdf_pages(path: Path) -> Iterator[pymupdf.Page]:
    """Every page of every PDF attachment, in order."""
    for part in _read(path).walk():
        name = (part.get_filename() or "").lower()
        if part.get_content_type() == "application/pdf" or name.endswith(".pdf"):
            with pymupdf.open(stream=part.get_content(), filetype="pdf") as pdf:  # type: ignore[no-untyped-call]
                yield from pdf


def headers(path: Path) -> tuple[str, str]:
    """The sender and the subject."""
    message = _read(path)
    return str(message.get("From", "")), str(message.get("Subject", ""))


def email_text(path: Path) -> str:
    parts: list[str] = []
    body = _read(path).get_body(preferencelist=("plain", "html"))
    if body is not None:
        parts.append(body.get_content())
    parts.extend(page.get_text() for page in pdf_pages(path))  # type: ignore[no-untyped-call]
    return "\n".join(parts)
