"""One trace per message, GenAI spans without content, and trace ids on every log line."""

import json
import re
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest
from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository, StubClassifier, StubExtractor
from fastapi.testclient import TestClient
from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import ExportLogsServiceRequest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind

from billflow import cli, logs, telemetry
from billflow.extraction.anthropic_adapter import AnthropicExtractor
from billflow.review.export import export_payables
from billflow.review.web import create_app
from billflow.workflow.graph import process_email

IBAN = SAMPLE_BILL.iban
NODES = ["node.load", "node.classify", "node.decode_qr", "node.extract", "node.save"]


@pytest.fixture(autouse=True)
def tracing_on(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.delenv("OTEL_SDK_DISABLED")
    logs.configure("debug")
    yield
    telemetry.shutdown()


def traced(run: Any) -> list[ReadableSpan]:
    exporter = InMemorySpanExporter()
    telemetry.configure(exporter)
    run()
    telemetry.shutdown()
    return list(exporter.get_finished_spans())


def model(answer: str, stop: str, tokens: tuple[int, int], name: str) -> AnthropicExtractor:
    body: dict[str, Any] = {"id": "msg_1", "type": "message", "role": "assistant", "model": name}
    body["content"] = [{"type": "text", "text": answer}]
    body["stop_reason"] = stop
    body["usage"] = {"input_tokens": tokens[0], "output_tokens": tokens[1]}
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json=body))
    http = anthropic.DefaultHttpxClient(transport=transport)
    client = anthropic.Anthropic(api_key="test", http_client=http)
    return AnthropicExtractor(client, name, "SECRET-PROMPT")


def test_each_message_is_one_trace_with_a_span_per_node() -> None:
    extractor, classifier, repository = StubExtractor(), StubClassifier(), MemoryRepository()

    def twice() -> None:
        process_email(SAMPLE_EML, extractor, repository, classifier)
        process_email(SAMPLE_EML, extractor, repository, StubClassifier("receipt"))

    spans = traced(twice)
    first, second = [s for s in spans if s.parent is None]
    assert [first.name, second.name] == ["process.message"] * 2
    assert first.context.trace_id != second.context.trace_id
    for root, nodes in ((first, NODES), (second, NODES[:2])):
        children = [s for s in spans if s.parent and s.parent.span_id == root.context.span_id]
        assert [s.name for s in children] == nodes
        assert {s.context.trace_id for s in children} == {root.context.trace_id}
    assert len(spans) == 2 + 5 + 2


def test_model_calls_carry_gen_ai_attributes_and_no_content() -> None:
    repository = MemoryRepository()
    label = json.dumps({"label": "bill", "language": "en"})
    classify = model(label, "end_turn", (11, 3), "small-model")
    extract = model(SAMPLE_BILL.model_dump_json(), "stop_sequence", (222, 44), "big-model")
    spans = traced(lambda: process_email(SAMPLE_EML, extract, repository, classify))
    calls = {s.name: s for s in spans if s.name.startswith("chat ")}
    expected = [
        ("small-model", "node.classify", "end_turn", 11, 3),
        ("big-model", "node.extract", "stop_sequence", 222, 44),
    ]
    names = {s.context.span_id: s.name for s in spans}
    assert len(calls) == 2
    for name, node, stop, sent, received in expected:
        span = calls[f"chat {name}"]
        assert span.kind is SpanKind.CLIENT
        assert span.parent and names[span.parent.span_id] == node
        assert dict(span.attributes or {}) == {
            "gen_ai.operation.name": "chat",
            "gen_ai.provider.name": "anthropic",
            "gen_ai.request.model": name,
            "gen_ai.usage.input_tokens": sent,
            "gen_ai.usage.output_tokens": received,
            "gen_ai.response.finish_reasons": (stop,),
        }
    everything = "".join(s.to_json() for s in spans)
    for content in ("SECRET-PROMPT", "Amount due", IBAN, SAMPLE_BILL.vendor):
        assert content not in everything


@pytest.mark.parametrize(
    ("answer", "stop"),
    [(f'{{"vendor": "{IBAN}"}}', "end_turn"), (f'{{"vendor": "{IBAN}', "max_tokens")],
    ids=["off-schema", "cut-off"],
)
def test_a_failure_marks_its_spans_without_quoting_the_completion(answer: str, stop: str) -> None:
    classifier, repository = StubClassifier(), MemoryRepository()
    broken = model(answer, stop, (222, 16000), "big-model")

    def run() -> None:
        with pytest.raises(ValueError):
            process_email(SAMPLE_EML, broken, repository, classifier)

    spans = traced(run)
    failed = {s.name: s for s in spans if not s.status.is_ok and s.status.description}
    assert set(failed) == {"process.message", "node.extract", "chat big-model"}
    assert {s.status.description for s in failed.values()} == {"ValidationError"}
    assert IBAN not in "".join(s.to_json() for s in spans)
    call = dict(failed["chat big-model"].attributes or {})
    keys = ("usage.input_tokens", "usage.output_tokens", "response.finish_reasons")
    assert [call.get(f"gen_ai.{key}") for key in keys] == [222, 16000, (stop,)]


def test_every_log_line_carries_the_ids_of_the_active_span(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    extractor, classifier, repository = StubExtractor(), StubClassifier(), MemoryRepository()
    logs.configure("debug")  # again, so that the lines go to the captured stderr

    def run() -> None:
        process_email(SAMPLE_EML, extractor, repository, classifier)
        process_email(SAMPLE_EML, extractor, repository, classifier)
        web = TestClient(create_app(repository), base_url="http://127.0.0.1:8000")
        form = {name: str(value) for name, value in SAMPLE_BILL.model_dump().items()}
        web.post("/bills/1/approve", data=form)
        web.post("/bills/2/reject")
        assert export_payables(repository, tmp_path)

    spans = {f"{s.context.span_id:016x}": s for s in traced(run)}
    lines = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    assert {line["event"] for line in lines} >= {"bill.approved", "payables.exported"}
    for line in lines:
        span = spans[line["span_id"]]
        assert line["trace_id"] == f"{span.context.trace_id:032x}"
        if "node" in line:
            assert span.name == f"node.{line['node']}"


class Collector(BaseHTTPRequestHandler):
    spans: list[str] = []
    records: list[Any] = []

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/v1/traces":
            for spans in ExportTraceServiceRequest.FromString(body).resource_spans:
                self.spans += [s.name for scope in spans.scope_spans for s in scope.spans]
        elif self.path == "/v1/logs":
            for logged in ExportLogsServiceRequest.FromString(body).resource_logs:
                assert "billflow" in str(logged.resource)
                self.records += [r for scope in logged.scope_logs for r in scope.log_records]
        self.send_response(200)
        self.end_headers()


def process(monkeypatch: pytest.MonkeyPatch, endpoint: str) -> MemoryRepository:
    repository = MemoryRepository()
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    monkeypatch.setattr(cli, "open_extractor", StubExtractor)
    monkeypatch.setattr(cli, "open_classifier", StubClassifier)
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", endpoint)
    assert cli.main(["process", str(SAMPLE_EML)]) == 0
    telemetry.shutdown()
    return repository


def test_the_cli_sends_traces_and_redacted_logs_to_the_collector(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    server = HTTPServer(("127.0.0.1", 0), Collector)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    process(monkeypatch, f"http://127.0.0.1:{server.server_port}")
    server.shutdown()
    assert sorted(Collector.spans) == sorted(["process.message", *NODES])
    assert len(Collector.records) >= 5
    for record in Collector.records:
        line = json.loads(record.body.string_value)
        ids = (record.trace_id.hex(), record.span_id.hex())
        assert (line["trace_id"], line["span_id"]) == ids
        assert IBAN not in str(record)


def test_processing_succeeds_when_the_collector_is_down(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert len(process(monkeypatch, "http://127.0.0.1:1").bills) == 1
    lines = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    assert all(re.fullmatch("[0-9a-f]{32}", line["trace_id"]) for line in lines)


def test_only_the_telemetry_package_knows_how_telemetry_leaves() -> None:
    source = Path(__file__).parent.parent / "src" / "billflow"
    exporting = re.compile(r"opentelemetry\.(sdk|exporter|proto)|datadog|langfuse|honeycomb")
    offenders = [
        path.name
        for path in source.rglob("*.py")
        if "telemetry" not in path.parts and exporting.search(path.read_text())
    ]
    assert offenders == []
