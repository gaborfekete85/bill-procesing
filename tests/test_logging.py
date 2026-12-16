"""The pipeline's JSON log events: their shape, redaction and level. Logs go to stderr."""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository, StubClassifier, StubExtractor
from fastapi.testclient import TestClient
from pydantic import BaseModel
from qr_bills import QRR, qr_bill, qr_email, qr_pdf

from billflow import cli
from billflow.review.web import create_app

IBAN = "CH9300762011623852957"
ADDRESS = "billing@example.com"
HASHED = f"email:{hashlib.sha256(ADDRESS.encode()).hexdigest()[:12]}"
INFO_EVENTS = [
    "message.received",
    "message.classified",
    "qr.decoded",
    "extraction.completed",
    "bill.saved",
]
ROOT = Path(__file__).parent.parent


@pytest.fixture(autouse=True)
def stubs(
    monkeypatch: pytest.MonkeyPatch, extractor: StubExtractor, repository: MemoryRepository
) -> None:
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    monkeypatch.setattr(cli, "open_extractor", lambda: extractor)
    monkeypatch.setattr(cli, "open_classifier", StubClassifier)


def logged(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    """Every line of stderr, each of which must be one JSON object."""
    return [json.loads(line) for line in capsys.readouterr().err.splitlines()]


def process(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    assert cli.main(["process", str(SAMPLE_EML)]) == 0
    return logged(capsys)


def test_process_logs_one_named_json_event_per_step(capsys: pytest.CaptureFixture[str]) -> None:
    events = process(capsys)
    assert [e["event"] for e in events] == INFO_EVENTS
    for e in events:
        assert (e["level"], e["service"]) == ("info", "billflow")
        assert datetime.fromisoformat(e["timestamp"]).utcoffset() is not None
    assert [e["node"] for e in events] == ["load", "classify", "decode_qr", "extract", "save"]
    [message_id] = {e["message_id"] for e in events}
    assert isinstance(message_id, int)
    received, classified, decoded, extracted, saved = events
    assert received["sender"] == HASHED
    assert (classified["label"], classified["language"]) == ("bill", "en")
    assert decoded["found"] is False
    assert extracted["from_qr"] == []
    assert saved["bill_id"] == 1


def test_iban_and_email_address_never_reach_the_logs(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "debug")
    assert cli.main(["process", str(SAMPLE_EML)]) == 0
    err = capsys.readouterr().err
    assert IBAN not in err and ADDRESS not in err
    assert "****2957" in err and HASHED in err


@pytest.mark.parametrize(
    "value, expected",
    [
        (IBAN, "****2957"),
        ("CH93 0076 2011 6238 5295 7", "****2957"),
        ("ch9300762011623852957", "****2957"),
        ("CH93-0076-2011-6238-5295-7", "****2957"),
        ("CH93  0076  2011  6238  5295  7", "****2957"),
        ("CH93\u00a00076\u00a02011\u00a06238\u00a05295\u00a07", "****2957"),
        ("CH93\n0076 2011 6238 5295 7", "****2957"),
        (f"IBAN:{IBAN}.", "IBAN:****2957."),
        ("Billing@Example.com", HASHED),
        (f"Muster <{ADDRESS}>.", f"Muster <{HASHED}>."),
    ],
)
def test_redaction_covers_the_ways_they_are_written(
    value: str,
    expected: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    class Extractor:
        def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
            return schema.model_validate(SAMPLE_BILL.model_dump() | {"iban": value})

    monkeypatch.setattr(cli, "open_extractor", Extractor)
    [extracted] = [e for e in process(capsys) if e["event"] == "extraction.completed"]
    assert extracted["iban"] == expected


@pytest.mark.parametrize(
    "level, debug, info",
    [(None, False, True), ("", False, True), ("debug", True, True), ("ERROR", False, False)],
)
def test_the_configured_level_is_honoured(
    level: str | None,
    debug: bool,
    info: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    if level is not None:
        monkeypatch.setenv("LOG_LEVEL", level)
    events = process(capsys)
    names = [e["event"] for e in events if e["level"] == "debug"]
    expected = ["node.started"] * 5
    assert [n for n in names if n == "node.started"] == (expected if debug else [])
    assert bool(names) is debug
    assert [e["event"] for e in events if e["level"] == "info"] == (INFO_EVENTS if info else [])


def test_a_failing_step_logs_its_node_and_error_type_only(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class Broken:
        def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
            raise ValueError(f"cannot read {IBAN}")

    monkeypatch.setattr(cli, "open_extractor", Broken)
    with pytest.raises(ValueError):
        cli.main(["process", str(SAMPLE_EML)])
    err = capsys.readouterr().err
    assert IBAN not in err
    failed = json.loads(err.splitlines()[-1])
    assert (failed["event"], failed["level"]) == ("node.failed", "error")
    assert (failed["node"], failed["error"]) == ("extract", "ValueError")
    assert isinstance(failed["message_id"], int)


def test_review_and_export_log_events_with_the_bill_id(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repository: MemoryRepository,
) -> None:
    monkeypatch.chdir(tmp_path)
    process(capsys)
    assert cli.main(["process", str(SAMPLE_EML)]) == 0
    capsys.readouterr()
    web = TestClient(create_app(repository), base_url="http://127.0.0.1:8000")
    form = {name: str(value) for name, value in SAMPLE_BILL.model_dump().items()}
    web.post("/bills/1/approve", data=form | {"vendor": "Other AG"})
    web.post("/bills/2/reject")
    web.post("/bills/2/reject")  # already decided: nothing happens, nothing is logged
    assert cli.main(["export"]) == 0
    approved, rejected, exported = logged(capsys)
    assert (approved["event"], approved["bill_id"], approved["changed"]) == (
        "bill.approved",
        1,
        ["vendor"],
    )
    assert (rejected["event"], rejected["bill_id"]) == ("bill.rejected", 2)
    assert (exported["event"], exported["count"]) == ("payables.exported", 1)


def test_events_tell_what_the_qr_code_provided(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "debug")
    path = qr_email(tmp_path, qr_pdf(qr_bill(**QRR)))
    assert cli.main(["process", str(path)]) == 0
    events = {e["event"]: e for e in logged(capsys)}
    from_qr = ["iban", "creditor", "amount", "currency", "payment_reference"]
    assert events["qr.decoded"]["found"] is True
    assert events["extraction.completed"]["from_qr"] == from_qr
    assert events["extraction.requested"]["fields"] == [
        "vendor",
        "invoice_number",
        "issue_date",
        "due_date",
    ]
    assert events["message.received"]["message_id"] != process(capsys)[0]["message_id"]


def test_readme_lists_every_event_name() -> None:
    source = "".join(path.read_text() for path in (ROOT / "src").rglob("*.py"))
    names = set(re.findall(r'\bevent\(\s*"([a-z_.]+)"', source))
    assert set(INFO_EVENTS) <= names
    readme = (ROOT / "README.md").read_text()
    assert [name for name in sorted(names) if f"| `{name}` |" not in readme] == []
