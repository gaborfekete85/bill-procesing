"""Read the Swiss QR code on a bill: the Swiss Payments Code, a published line-based format."""

from decimal import Decimal
from pathlib import Path

import pymupdf
import zxingcpp
from pydantic import BaseModel

from billflow.documents.email import pdf_pages


class QrBill(BaseModel):
    iban: str  # IBAN or QR-IBAN
    creditor: str
    amount: Decimal | None  # None when the payer fills it in
    currency: str
    payment_reference: str  # empty when the code says there is none


def parse_payload(payload: str) -> QrBill | None:
    """The typed fields of a version 2 Swiss Payments Code, or None for any other text."""
    lines = payload.splitlines()
    if len(lines) < 31 or lines[0] != "SPC" or not lines[1].startswith("02") or lines[30] != "EPD":
        return None
    return QrBill(
        iban=lines[3],
        creditor=lines[5],
        amount=Decimal(lines[18]) if lines[18] else None,
        currency=lines[19],
        payment_reference=lines[28],
    )


def read_qr_bill(path: Path) -> QrBill | None:
    """The one payment slip in the email's PDFs. Several different slips count as none."""
    found: list[QrBill] = []
    for page in pdf_pages(path):
        pixels = page.get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
        image = zxingcpp.ImageView(
            pixels.samples,  # type: ignore[arg-type]  # any buffer works, the stub says ndarray
            pixels.width,
            pixels.height,
            zxingcpp.ImageFormat.Lum,
        )
        for code in zxingcpp.read_barcodes(
            image, formats=zxingcpp.BarcodeFormats(zxingcpp.BarcodeFormat.QRCode)
        ):
            bill = parse_payload(code.text)
            if bill is not None and bill not in found:
                found.append(bill)
    return found[0] if len(found) == 1 else None
