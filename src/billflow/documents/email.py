"""Turn a saved email into the text the model reads: the body, then each PDF attachment."""

from email import message_from_bytes, policy
from pathlib import Path

import pymupdf


def email_text(path: Path) -> str:
    message = message_from_bytes(path.read_bytes(), policy=policy.default)
    parts: list[str] = []
    body = message.get_body(preferencelist=("plain", "html"))
    if body is not None:
        parts.append(body.get_content())
    for attachment in message.iter_attachments():
        if attachment.get_content_type() == "application/pdf":
            with pymupdf.open(stream=attachment.get_content(), filetype="pdf") as pdf:  # type: ignore[no-untyped-call]
                parts.extend(page.get_text() for page in pdf)
    return "\n".join(parts)
