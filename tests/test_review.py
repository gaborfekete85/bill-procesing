"""The review page, the payables list and `billflow export`, up to the CSV file.

Every test that takes `store` runs on the in-memory repository, and again on Postgres when
BILLFLOW_TEST_DATABASE_URL is set.
"""

import csv
import os
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest
from conftest import (
    SAMPLE_BILL,
    SAMPLE_EML,
    MemoryRepository,
    StubClassifier,
    StubExtractor,
    stored,
)
from fastapi.testclient import TestClient

from billflow import cli
from billflow.extraction.schema import StoredBill
from billflow.review.web import create_app
from billflow.storage.db import BillRepository, PostgresBillRepository

DATABASE_URL = os.environ.get("BILLFLOW_TEST_DATABASE_URL", "")
BASE_URL = "http://127.0.0.1:8000"
FIELDS = {name: str(value) for name, value in SAMPLE_BILL.model_dump().items()} | {"creditor": ""}
SECOND = SAMPLE_BILL.model_copy(update={"vendor": "Second AG", "invoice_number": "SECOND-7"})


@pytest.fixture(
    params=[
        "memory",
        pytest.param(
            "postgres",
            marks=pytest.mark.skipif(not DATABASE_URL, reason="no test database"),
        ),
    ]
)
def store(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> BillRepository:
    repository: BillRepository
    if request.param == "memory":
        repository = MemoryRepository()
    else:
        with psycopg.connect(DATABASE_URL) as connection:
            connection.execute("DROP TABLE IF EXISTS bills")
        repository = PostgresBillRepository(DATABASE_URL)
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    return repository


def web(repository: BillRepository) -> TestClient:
    return TestClient(create_app(repository), base_url=BASE_URL)


def exported_rows(tmp_path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in sorted((tmp_path / "exports").glob("*.csv")):
        with path.open(newline="", encoding="utf-8-sig") as file:
            rows.extend(csv.DictReader(file))
    return rows


def test_review_page_lists_every_field_of_each_waiting_bill(store: BillRepository) -> None:
    from_qr = StoredBill(
        **SECOND.model_dump(),
        creditor="Creditor GmbH",
        sources=dict.fromkeys(type(SECOND).model_fields, "qr"),
    )
    store.save(stored(SAMPLE_BILL))
    store.save(from_qr)
    response = web(store).get("/")
    assert response.status_code == 200
    for bill_id, fields in (
        (1, FIELDS),
        (2, FIELDS | {"vendor": "Second AG", "invoice_number": "SECOND-7"}),
    ):
        form = response.text.split(f'action="/bills/{bill_id}/approve"')[1].split("</form>")[0]
        for name, value in fields.items():
            if (bill_id, name) == (2, "creditor"):
                value = "Creditor GmbH"
            assert f'name="{name}" value="{value}"' in form
        assert f'formaction="/bills/{bill_id}/reject"' in form
        # Enter in a field submits through the first button, which must not be Approve.
        assert form.index("<button disabled hidden></button>") < form.index("<input")


def test_review_page_escapes_text_from_the_email(store: BillRepository) -> None:
    store.save(stored(SAMPLE_BILL.model_copy(update={"vendor": '"><script>x()</script>'})))
    page = web(store).get("/").text
    assert "<script>" not in page
    assert 'value="&quot;&gt;&lt;script&gt;x()&lt;/script&gt;"' in page


def test_approving_stores_the_corrected_values(store: BillRepository) -> None:
    store.save(stored(SAMPLE_BILL))
    edits = {"amount": "190.00", "due_date": "2027-01-15", "creditor": "Muster Holding"}
    response = web(store).post("/bills/1/approve", data=FIELDS | edits, follow_redirects=False)
    assert (response.status_code, response.headers["location"]) == (303, "/")
    [bill] = store.list_bills()
    assert bill == StoredBill.model_validate(
        FIELDS
        | edits
        | {
            "sources": dict.fromkeys(type(SAMPLE_BILL).model_fields, "llm")
            | {"amount": "human", "due_date": "human", "creditor": "human"}
        }
    )
    assert list(store.bills_with_status("approved")) == [1]
    assert store.bills_with_status("review") == {}


def test_approving_without_edits_keeps_the_bill_and_its_sources(store: BillRepository) -> None:
    store.save(stored(SAMPLE_BILL))
    web(store).post("/bills/1/approve", data=FIELDS)
    assert store.list_bills() == [stored(SAMPLE_BILL)]
    assert list(store.bills_with_status("approved")) == [1]


@pytest.mark.parametrize(
    "broken",
    [{"amount": "lots"}, {"amount": ""}, {"due_date": "31.12.2026"}, {"issue_date": ""}],
    ids=["word-amount", "empty-amount", "wrong-date-format", "empty-date"],
)
def test_an_unreadable_value_leaves_the_bill_waiting(
    store: BillRepository, broken: dict[str, str]
) -> None:
    store.save(stored(SAMPLE_BILL))
    response = web(store).post("/bills/1/approve", data=FIELDS | broken)
    assert response.status_code == 422
    assert list(store.bills_with_status("review")) == [1]
    assert store.list_bills() == [stored(SAMPLE_BILL)]


def test_a_rejected_bill_never_reaches_payables_or_the_export(
    store: BillRepository, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.save(stored(SAMPLE_BILL))
    store.save(stored(SECOND))
    client = web(store)
    client.post("/bills/1/reject", data=FIELDS)
    assert client.post("/bills/1/approve", data=FIELDS).status_code == 409
    assert "INV-2026-0042" not in client.get("/").text
    assert "INV-2026-0042" not in client.get("/payables").text
    client.post("/bills/2/approve", data=FIELDS | {"invoice_number": "SECOND-7"})
    assert client.post("/bills/2/reject", data=FIELDS).status_code == 409
    payables = client.get("/payables").text
    assert "SECOND-7" in payables and "INV-2026-0042" not in payables
    monkeypatch.chdir(tmp_path)
    assert cli.main(["export"]) == 0
    assert [row["invoice_number"] for row in exported_rows(tmp_path)] == ["SECOND-7"]


def test_export_writes_each_approved_bill_once(
    store: BillRepository,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    store.save(stored(SAMPLE_BILL))
    store.save(stored(SECOND))
    client = web(store)
    client.post("/bills/1/approve", data=FIELDS)
    assert cli.main(["export"]) == 0
    assert exported_rows(tmp_path) == [FIELDS]
    assert "Exported 1 bill(s) to exports/payables-" in capsys.readouterr().out

    assert cli.main(["export"]) == 0
    assert capsys.readouterr().out == "Nothing to export\n"
    assert len(list((tmp_path / "exports").iterdir())) == 1

    client.post("/bills/2/approve", data=FIELDS | {"invoice_number": "SECOND-7"})
    assert cli.main(["export"]) == 0
    assert sorted(row["invoice_number"] for row in exported_rows(tmp_path)) == [
        "INV-2026-0042",
        "SECOND-7",
    ]
    assert "INV-2026-0042" in client.get("/payables").text  # exported bills stay payables


def test_a_failed_write_leaves_the_bill_to_export(
    store: BillRepository, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    store.save(stored(SAMPLE_BILL))
    web(store).post("/bills/1/approve", data=FIELDS)
    (tmp_path / "exports").write_text("a file where the folder should be")
    with pytest.raises(OSError):
        cli.main(["export"])
    (tmp_path / "exports").unlink()
    assert cli.main(["export"]) == 0
    assert exported_rows(tmp_path) == [FIELDS]


@pytest.mark.parametrize("start", ["=", "+", "-", "@", "\t", "\r"])
def test_export_keeps_a_spreadsheet_from_running_text_as_a_formula(
    store: BillRepository, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, start: str
) -> None:
    monkeypatch.chdir(tmp_path)
    vendor = f"{start}HYPERLINK(1)"
    store.save(stored(SAMPLE_BILL.model_copy(update={"vendor": vendor, "amount": Decimal("-5")})))
    bill = store.list_bills()[0]
    assert store.approve(1, bill)
    cli.main(["export"])
    [row] = exported_rows(tmp_path)
    assert (row["vendor"], row["amount"]) == (f"'{vendor}", "-5")


@pytest.mark.parametrize(
    "headers",
    [{"origin": "http://evil.example"}, {"origin": "null"}, {"host": "evil.example"}],
    ids=["other-site", "opaque-origin", "other-host"],
)
def test_another_website_cannot_approve_a_bill(
    store: BillRepository, headers: dict[str, str]
) -> None:
    store.save(stored(SAMPLE_BILL))
    response = web(store).post("/bills/1/approve", data=FIELDS, headers=headers)
    assert response.status_code in (400, 403)
    assert list(store.bills_with_status("review")) == [1]


def test_the_page_itself_can_approve_a_bill(store: BillRepository) -> None:
    store.save(stored(SAMPLE_BILL))
    web(store).post("/bills/1/approve", data=FIELDS, headers={"origin": BASE_URL})
    assert list(store.bills_with_status("approved")) == [1]


def test_process_approve_and_export_end_to_end(
    store: BillRepository,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    extractor: StubExtractor,
) -> None:
    monkeypatch.setattr(cli, "open_extractor", lambda: extractor)
    monkeypatch.setattr(cli, "open_classifier", StubClassifier)
    assert cli.main(["process", str(SAMPLE_EML)]) == 0
    client = web(store)
    [bill_id] = store.bills_with_status("review")
    assert "INV-2026-0042" in client.get("/").text
    client.post(f"/bills/{bill_id}/approve", data=FIELDS | {"amount": "180.00"})
    monkeypatch.chdir(tmp_path)
    assert cli.main(["export"]) == 0
    assert exported_rows(tmp_path) == [FIELDS | {"amount": "180.00"}]


def test_review_command_serves_the_page_on_this_machine_only(
    monkeypatch: pytest.MonkeyPatch, repository: MemoryRepository
) -> None:
    served: list[tuple[str, int]] = []
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    monkeypatch.setattr(
        "uvicorn.run", lambda app, host, port: served.append((host, port)), raising=True
    )
    assert cli.main(["review"]) == 0
    assert served == [("127.0.0.1", 8000)]
