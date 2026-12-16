"""Synthetic Swiss QR bills, generated with the qrbill library and emailed as PDF attachments."""

import io
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import pymupdf
from qrbill import QRBill  # type: ignore[import-untyped]

QRR: dict[str, Any] = {
    "account": "CH4431999123000889012",
    "amount": "1949.75",
    "currency": "CHF",
    "reference_number": "210000000003139471430009017",
}
SCOR: dict[str, Any] = {
    "account": "CH9300762011623852957",
    "amount": "12.50",
    "currency": "EUR",
    "reference_number": "RF18539007547034",
}
CREDITOR = {"name": "Robert Schneider AG", "pcode": "2501", "city": "Biel", "country": "CH"}


def qr_bill(**fields: Any) -> QRBill:
    return QRBill(creditor=CREDITOR, **fields)


def qr_pdf(*bills: QRBill) -> bytes:
    """A text page, then one page for each payment slip."""
    document = pymupdf.open()  # type: ignore[no-untyped-call]
    document.new_page().insert_text((72, 72), "Your bill")
    for bill in bills:
        svg = io.StringIO()
        bill.as_svg(svg)
        slip = pymupdf.open(stream=svg.getvalue().encode(), filetype="svg")  # type: ignore[no-untyped-call]
        pdf = slip.convert_to_pdf()  # type: ignore[no-untyped-call]
        document.insert_pdf(pymupdf.open(stream=pdf, filetype="pdf"))  # type: ignore[no-untyped-call]
    return bytes(document.tobytes())  # type: ignore[no-untyped-call]


def qr_email(directory: Path, *pdfs: bytes) -> Path:
    message = EmailMessage()
    message.set_content("see attached")
    for number, pdf in enumerate(pdfs):
        message.add_attachment(pdf, maintype="application", subtype="pdf", filename=f"{number}.pdf")
    path = directory / "bill.eml"
    path.write_bytes(bytes(message))
    return path
