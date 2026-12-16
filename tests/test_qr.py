"""The Swiss QR code: decoded without a model, stored as is, and labelled with its source."""

from decimal import Decimal
from pathlib import Path

import pytest
from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository, StubExtractor, stored
from qr_bills import CREDITOR, QRR, SCOR, qr_bill, qr_email, qr_pdf

from billflow import cli
from billflow.documents.qr import QrBill, parse_payload
from billflow.workflow import nodes
from billflow.workflow.graph import process_email

NO_REFERENCE = {key: value for key, value in SCOR.items() if key != "reference_number"}
OPEN_AMOUNT = {key: value for key, value in QRR.items() if key != "amount"}
LLM_FIELDS = set(type(SAMPLE_BILL).model_fields)
DETAILS = {"vendor", "invoice_number", "issue_date", "due_date"}
PAYLOAD: str = qr_bill(**QRR).qr_data()


def fields(generated: dict[str, str]) -> QrBill:
    """What decoding must give back for a generated bill."""
    return QrBill(
        iban=generated["account"],
        creditor=CREDITOR["name"],
        amount=Decimal(generated["amount"]) if "amount" in generated else None,
        currency=generated["currency"],
        payment_reference=generated.get("reference_number", ""),
    )


def decode(path: Path) -> QrBill | None:
    return nodes.decode_qr({"path": path})["qr"]


@pytest.mark.parametrize("generated", [QRR, SCOR, NO_REFERENCE, OPEN_AMOUNT])
def test_decodes_the_generated_values(generated: dict[str, str], tmp_path: Path) -> None:
    assert decode(qr_email(tmp_path, qr_pdf(qr_bill(**generated)))) == fields(generated)


def test_only_one_distinct_slip_counts(tmp_path: Path) -> None:
    pdf = qr_pdf(qr_bill(**QRR))
    assert decode(qr_email(tmp_path, pdf, pdf)) == fields(QRR)
    assert decode(qr_email(tmp_path, pdf, qr_pdf(qr_bill(**SCOR)))) is None
    assert decode(SAMPLE_EML) is None


def test_parses_a_payload_with_either_line_break() -> None:
    assert parse_payload(PAYLOAD) == fields(QRR)
    assert parse_payload(PAYLOAD.replace("\r\n", "\n")) == fields(QRR)


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "https://example.com",
        PAYLOAD.replace("SPC", "XYZ"),
        PAYLOAD.replace("0200", "0300"),
        PAYLOAD.replace("EPD", ""),
        PAYLOAD[:60],
    ],
)
def test_ignores_what_is_not_a_swiss_payment_code(payload: str) -> None:
    assert parse_payload(payload) is None


@pytest.mark.parametrize(
    ("generated", "asked"), [(QRR, DETAILS), (OPEN_AMOUNT, DETAILS | {"amount"})]
)
def test_qr_values_are_stored_and_the_model_fills_the_rest(
    generated: dict[str, str],
    asked: set[str],
    tmp_path: Path,
    extractor: StubExtractor,
    repository: MemoryRepository,
) -> None:
    path = qr_email(tmp_path, qr_pdf(qr_bill(**generated)))
    bill = process_email(path, extractor, repository)

    assert repository.bills == [bill]
    assert extractor.asked == [asked]
    from_qr = fields(generated).model_dump(exclude_none=True)
    assert bill.model_dump(exclude={"sources"}) == from_qr | SAMPLE_BILL.model_dump(include=asked)
    assert bill.sources == dict.fromkeys(asked, "llm") | dict.fromkeys(from_qr, "qr")


def test_without_a_qr_code_the_model_fills_every_field(
    extractor: StubExtractor, repository: MemoryRepository
) -> None:
    bill = process_email(SAMPLE_EML, extractor, repository)
    assert extractor.asked == [LLM_FIELDS]
    assert bill == stored(SAMPLE_BILL)
    assert bill.creditor is None
    assert bill.sources == dict.fromkeys(LLM_FIELDS, "llm")


def test_bills_list_shows_which_fields_came_from_the_qr_code(
    tmp_path: Path,
    extractor: StubExtractor,
    repository: MemoryRepository,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    process_email(qr_email(tmp_path, qr_pdf(qr_bill(**QRR))), extractor, repository)
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    assert cli.main(["bills", "list"]) == 0
    assert capsys.readouterr().out == (
        "Muster Energie AG | 1949.75 CHF | due 2026-12-31 | CH4431999123000889012"
        " | ref 210000000003139471430009017 | creditor Robert Schneider AG"
        " | from qr: amount, currency, iban, payment_reference, creditor\n"
    )
