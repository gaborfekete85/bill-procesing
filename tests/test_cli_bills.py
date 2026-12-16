"""`process` and `bills list` end to end, with a stubbed model.

The Postgres test needs `docker compose up -d` and BILLFLOW_TEST_DATABASE_URL; the live test
also needs LLM_API_KEY and BILLFLOW_LIVE=1. Both are skipped by default.
"""

import os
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
from qr_bills import QRR, qr_bill, qr_email, qr_pdf

from billflow import cli
from billflow.storage.db import CREATE_TABLE, PostgresBillRepository
from billflow.workflow.graph import process_email

DATABASE_URL = os.environ.get("BILLFLOW_TEST_DATABASE_URL", "")
needs_postgres = pytest.mark.skipif(not DATABASE_URL, reason="no test database")


def test_bills_list_shows_each_stored_bill(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repository: MemoryRepository,
) -> None:
    second_bill = SAMPLE_BILL.model_copy(update={"vendor": "Second AG", "currency": "EUR"})
    repository.save(stored(SAMPLE_BILL))
    repository.save(stored(second_bill))
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    assert cli.main(["bills", "list"]) == 0
    first, second = capsys.readouterr().out.splitlines()
    assert first.split(" | ") == [
        "Muster Energie AG",
        "184.35 CHF",
        "due 2026-12-31",
        "CH9300762011623852957",
    ]
    assert second.startswith("Second AG | 184.35 EUR | ")


def run_process_then_list(capsys: pytest.CaptureFixture[str]) -> None:
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute("DROP TABLE IF EXISTS bills")
    assert cli.main(["process", str(SAMPLE_EML)]) == 0
    with psycopg.connect(DATABASE_URL) as connection:
        rows = connection.execute("SELECT * FROM bills").fetchall()
    assert len(rows) == 1
    *fields, creditor, sources, status, exported_at = rows[0][1:]
    assert (status, exported_at) == ("review", None)
    assert all(value not in (None, "") for value in fields)
    assert creditor is None and set(sources.values()) == {"llm"}
    assert cli.main(["bills", "list"]) == 0
    assert "184.35 CHF | due 2026-12-31 | CH93" in capsys.readouterr().out


@needs_postgres
def test_process_stores_one_complete_bill_in_postgres(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    extractor: StubExtractor,
) -> None:
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    monkeypatch.setattr(cli, "open_extractor", lambda: extractor)
    monkeypatch.setattr(cli, "open_classifier", StubClassifier)
    run_process_then_list(capsys)


@needs_postgres
@pytest.mark.skipif(os.environ.get("BILLFLOW_LIVE") != "1", reason="live model test")
def test_live_model_fills_every_field(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    run_process_then_list(capsys)


@needs_postgres
def test_postgres_keeps_sources_and_upgrades_the_old_table(
    tmp_path: Path, extractor: StubExtractor
) -> None:
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute("DROP TABLE IF EXISTS bills")
        connection.execute(CREATE_TABLE)  # the table before this ticket
        connection.cursor().execute(
            f"INSERT INTO bills ({', '.join(type(SAMPLE_BILL).model_fields)}) "
            f"VALUES ({', '.join(['%s'] * 8)})",
            list(SAMPLE_BILL.model_dump().values()),
        )
    repository = PostgresBillRepository(DATABASE_URL)
    path = qr_email(tmp_path, qr_pdf(qr_bill(**QRR)))
    from_qr = process_email(path, extractor, repository, StubClassifier())
    assert PostgresBillRepository(DATABASE_URL).list_bills() == [stored(SAMPLE_BILL), from_qr]
    assert repository.list_messages()[-1].label == "bill"


def test_readme_explains_how_to_run_it() -> None:
    readme = (Path(__file__).parent.parent / "README.md").read_text()
    for command in ("docker compose up -d", "billflow process ", "billflow bills list"):
        assert command in readme
