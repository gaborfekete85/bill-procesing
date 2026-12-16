"""Each node on its own with a stubbed model, then the whole graph on the fixture email."""

from email.message import EmailMessage
from pathlib import Path

import pymupdf
import pytest
from conftest import (
    SAMPLE_BILL,
    SAMPLE_EML,
    MemoryRepository,
    StubClassifier,
    StubExtractor,
    stored,
)

from billflow.workflow import nodes
from billflow.workflow.graph import process_email


def test_load_reads_the_body_and_the_pdf_text() -> None:
    text = nodes.load({"path": SAMPLE_EML})["text"]
    assert "please find your December bill attached" in text
    assert "Amount due: CHF 184.35" in text
    assert "IBAN: CH93 0076 2011 6238 5295 7" in text


def pdf_bytes() -> bytes:
    document = pymupdf.open()  # type: ignore[no-untyped-call]
    document.new_page().insert_text((72, 72), "Amount due: CHF 999.00")
    return bytes(document.tobytes())  # type: ignore[no-untyped-call]


def attached(subtype: str, filename: str) -> EmailMessage:
    message = EmailMessage()
    message.set_content("see attached")
    message.add_attachment(pdf_bytes(), maintype="application", subtype=subtype, filename=filename)
    return message


def nested_inline() -> EmailMessage:
    related = EmailMessage()
    related.set_content("<p>see attached</p>", subtype="html")
    related.add_attachment(
        pdf_bytes(), maintype="application", subtype="pdf", filename="i.pdf", disposition="inline"
    )
    message = EmailMessage()
    message.set_content("see attached")
    message.make_alternative()
    message.attach(related)
    return message


@pytest.mark.parametrize(
    "message",
    [
        attached("octet-stream", "invoice.pdf"),
        attached("octet-stream", "INVOICE.PDF"),
        nested_inline(),
    ],
    ids=["octet-stream", "upper-case-name", "nested-inline"],
)
def test_load_reads_the_pdf_in_common_layouts(message: EmailMessage, tmp_path: Path) -> None:
    path = tmp_path / "bill.eml"
    path.write_bytes(bytes(message))
    assert nodes.load({"path": path})["text"].count("Amount due: CHF 999.00") == 1


def test_load_ignores_an_attachment_that_is_not_a_pdf(tmp_path: Path) -> None:
    path = tmp_path / "bill.eml"
    path.write_bytes(bytes(attached("octet-stream", "archive.zip")))
    assert nodes.load({"path": path})["text"] == "see attached\n"


def test_extract_sends_the_text_to_the_model(extractor: StubExtractor) -> None:
    assert nodes.extract({"text": "a bill"}, extractor) == {"bill": stored(SAMPLE_BILL)}
    assert extractor.texts == ["a bill"]


def test_save_stores_the_bill(repository: MemoryRepository) -> None:
    nodes.save({"bill": stored(SAMPLE_BILL)}, repository)
    assert repository.bills == [stored(SAMPLE_BILL)]


def test_graph_loads_extracts_and_saves_one_bill(
    classifier: StubClassifier, extractor: StubExtractor, repository: MemoryRepository
) -> None:
    assert process_email(SAMPLE_EML, extractor, repository, classifier) == stored(SAMPLE_BILL)
    assert repository.bills == [stored(SAMPLE_BILL)]
    assert extractor.asked == [set(type(SAMPLE_BILL).model_fields)]
    [sent] = extractor.texts
    assert "Amount due: CHF 184.35" in sent
