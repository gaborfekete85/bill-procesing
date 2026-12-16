"""`process` and `bills list` end to end, with a stubbed model.

The Postgres test needs `docker compose up -d` and BILLFLOW_TEST_DATABASE_URL; the live test
also needs LLM_API_KEY and BILLFLOW_LIVE=1. Both are skipped by default.
"""

import os
from pathlib import Path

import psycopg
import pytest
from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository, StubExtractor

from billflow import cli

DATABASE_URL = os.environ.get("BILLFLOW_TEST_DATABASE_URL", "")
needs_postgres = pytest.mark.skipif(not DATABASE_URL, reason="no test database")


def test_bills_list_shows_each_stored_bill(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repository: MemoryRepository,
) -> None:
    repository.save(SAMPLE_BILL)
    repository.save(SAMPLE_BILL.model_copy(update={"vendor": "Second AG", "currency": "EUR"}))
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
    assert all(value not in (None, "") for value in rows[0])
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
    run_process_then_list(capsys)


@needs_postgres
@pytest.mark.skipif(os.environ.get("BILLFLOW_LIVE") != "1", reason="live model test")
def test_live_model_fills_every_field(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    run_process_then_list(capsys)


def test_readme_explains_how_to_run_it() -> None:
    readme = (Path(__file__).parent.parent / "README.md").read_text()
    for command in ("docker compose up -d", "billflow process ", "billflow bills list"):
        assert command in readme
