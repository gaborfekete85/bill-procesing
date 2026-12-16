"""The Swiss QR code: decoded without a model, stored as is, and labelled with its source."""

from decimal import Decimal
from pathlib import Path

import pytest
from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository, StubExtractor, stored
from qr_bills import QRR, SCOR, qr_bill, qr_email, qr_pdf

from billflow import cli
from billflow.documents.qr import QrBill, parse_payload
from billflow.workflow import nodes
from billflow.workflow.graph import process_email

QRR_FIELDS = QrBill(
    iban="CH4431999123000889012",
    creditor="Robert Schneider AG",
    amount=Decimal("1949.75"),
    currency="CHF",
    payment_reference="210000000003139471430009017",
)
SCOR_FIELDS = QrBill(
    iban="CH9300762011623852957",
    creditor="Robert Schneider AG",
    amount=Decimal("12.50"),
    currency="EUR",
    payment_reference="RF18539007547034",
)
NO_REFERENCE = {key: value for key, value in SCOR.items() if key != "reference_number"}
OPEN_AMOUNT = {key: value for key, value in QRR.items() if key != "amount"}
DETAILS = {"vendor", "invoice_number", "issue_date", "due_date"}


def decode(path: Path) -> QrBill | None:
    return nodes.decode_qr({"path": path})["qr"]


@pytest.mark.parametrize(
    ("generated", "expected"),
    [
        (QRR, QRR_FIELDS),
        (SCOR, SCOR_FIELDS),
        (NO_REFERENCE, SCOR_FIELDS.model_copy(update={"payment_reference": ""})),
        (OPEN_AMOUNT, QRR_FIELDS.model_copy(update={"amount": None})),
    ],
    ids=["qr-reference", "creditor-reference", "no-reference", "open-amount"],
)
def test_decodes_the_generated_values(
    generated: dict[str, str], expected: QrBill, tmp_path: Path
) -> None:
    assert decode(qr_email(tmp_path, qr_pdf(qr_bill(**generated)))) == expected


def test_the_same_slip_twice_is_one_qr_bill(tmp_path: Path) -> None:
    pdf = qr_pdf(qr_bill(**QRR))
    assert decode(qr_email(tmp_path, pdf, pdf)) == QRR_FIELDS


def test_two_different_slips_are_left_to_the_model(tmp_path: Path) -> None:
    pdf = qr_pdf(qr_bill(**QRR), qr_bill(**SCOR))
    assert decode(qr_email(tmp_path, pdf)) is None


def test_a_bill_without_a_qr_code_decodes_to_nothing() -> None:
    assert decode(SAMPLE_EML) is None


PAYLOAD: str = qr_bill(**QRR).qr_data()


def test_parses_a_payload_with_either_line_break() -> None:
    assert parse_payload(PAYLOAD) == QRR_FIELDS
    assert parse_payload(PAYLOAD.replace("\r\n", "\n")) == QRR_FIELDS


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
    ids=["empty", "web-link", "other-type", "other-version", "no-trailer", "cut-off"],
)
def test_ignores_what_is_not_a_swiss_payment_code(payload: str) -> None:
    assert parse_payload(payload) is None


@pytest.mark.parametrize(
    ("generated", "expected", "asked"),
    [(QRR, QRR_FIELDS, DETAILS), (OPEN_AMOUNT, QRR_FIELDS, DETAILS | {"amount"})],
    ids=["all-money-fields", "open-amount"],
)
def test_qr_values_are_stored_and_the_model_fills_the_rest(
    generated: dict[str, str],
    expected: QrBill,
    asked: set[str],
    tmp_path: Path,
    extractor: StubExtractor,
    repository: MemoryRepository,
) -> None:
    path = qr_email(tmp_path, qr_pdf(qr_bill(**generated)))
    bill = process_email(path, extractor, repository)

    assert repository.bills == [bill]
    assert extractor.asked == [asked]
    from_model = SAMPLE_BILL.model_dump(include=asked)
    assert bill.model_dump(exclude={"sources"}) == expected.model_dump() | from_model
    assert bill.sources == {name: "llm" if name in asked else "qr" for name in bill.sources}
    assert set(bill.sources) == set(type(SAMPLE_BILL).model_fields) | {"creditor"}


def test_without_a_qr_code_the_model_fills_every_field(
    extractor: StubExtractor, repository: MemoryRepository
) -> None:
    bill = process_email(SAMPLE_EML, extractor, repository)
    assert extractor.asked == [set(type(SAMPLE_BILL).model_fields)]
    assert bill == stored(SAMPLE_BILL)
    assert bill.creditor is None
    assert bill.sources == dict.fromkeys(type(SAMPLE_BILL).model_fields, "llm")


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
