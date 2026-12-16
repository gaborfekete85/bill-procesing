"""The real Collector with this repo's configuration, and a fake Langfuse behind it.

Needs Docker: set BILLFLOW_DOCKER=1.
"""

import base64
import gzip
import os
import subprocess
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.proto.trace.v1.trace_pb2 import Span
from test_tracing import model, tracing_on  # noqa: F401 (tracing_on is a fixture)

from billflow import telemetry
from billflow.workflow.graph import process_email

pytestmark = pytest.mark.skipif(not os.environ.get("BILLFLOW_DOCKER"), reason="needs Docker")
ROOT = Path(__file__).parent.parent
COMPOSE = ["docker", "compose", "-p", "billflow-test", "-f", str(ROOT / "docker-compose.yml")]


def docker(*args: str) -> str:
    done = subprocess.run(args, capture_output=True, text=True, check=True, timeout=300)
    return done.stdout + done.stderr


class Langfuse(BaseHTTPRequestHandler):
    spans: list[Span]
    calls: list[tuple[str, str | None, str | None]]  # path, authorization, ingestion version

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.headers["Content-Encoding"] == "gzip":
            body = gzip.decompress(body)
        headers = (self.headers["Authorization"], self.headers["x-langfuse-ingestion-version"])
        self.calls.append((self.path, *headers))
        for resource in ExportTraceServiceRequest.FromString(body).resource_spans:
            self.spans += [span for scope in resource.scope_spans for span in scope.spans]
        self.send_response(200)
        self.end_headers()


@pytest.fixture
def langfuse() -> Iterator[str]:
    Langfuse.spans, Langfuse.calls = [], []
    server = HTTPServer(("0.0.0.0", 0), Langfuse)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://host.docker.internal:{server.server_port}/api/public/otel"
    server.shutdown()


def process_a_bill_through_a_collector(monkeypatch: pytest.MonkeyPatch, *options: str) -> None:
    name = f"billflow-test-{os.getpid()}"
    run = [*COMPOSE, "run", "-d", "--no-deps", "--name", name, "-p", "127.0.0.1::4318"]
    docker(*run, *options, "otel-lgtm")
    try:
        for _ in range(120):
            if "up and running" in docker("docker", "logs", name):
                break
            time.sleep(1)
        address = docker("docker", "port", name, "4318").strip()
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", f"http://{address}")
        telemetry.configure()
        label = '{"label": "bill", "language": "en"}'
        classifier = model(label, "end_turn", (1000, 10), "claude-haiku-5-5")
        answer = SAMPLE_BILL.model_dump_json()
        extractor = model(answer, "end_turn", (2000, 500), "claude-opus-5-5")
        process_email(SAMPLE_EML, extractor, MemoryRepository(), classifier)
        telemetry.shutdown()
        time.sleep(5)  # the Collector batches before it forwards
    finally:
        docker("docker", "rm", "-f", name)


def test_the_collector_accepts_the_configuration() -> None:
    validate = "cd /otel-lgtm && ./otelcol-contrib/otelcol-contrib validate "
    validate += "--feature-gates=service.profilesSupport "  # as the image runs it
    validate += "--config=file:./otelcol-config.yaml $OTELCOL_EXTRA_ARGS"
    run = [*COMPOSE, "run", "--rm", "--no-deps", "--entrypoint", "sh", "otel-lgtm"]
    docker(*run, "-c", f'test -n "$OTELCOL_EXTRA_ARGS" && {validate}')


def test_a_bills_model_calls_reach_langfuse_under_one_trace(
    monkeypatch: pytest.MonkeyPatch, langfuse: str
) -> None:
    process_a_bill_through_a_collector(monkeypatch, "-e", f"LANGFUSE_OTLP_ENDPOINT={langfuse}")
    spans = {span.name: span for span in Langfuse.spans}
    assert sorted(span.name for span in Langfuse.spans) == [
        "chat claude-haiku-5-5",
        "chat claude-opus-5-5",
        "process.message",
    ]
    assert len({span.trace_id for span in Langfuse.spans}) == 1
    costs = {
        name: {a.key: a.value.double_value for a in span.attributes}.get("gen_ai.usage.cost")
        for name, span in spans.items()
    }
    assert costs["chat claude-haiku-5-5"] == pytest.approx(0.000105)
    assert costs["chat claude-opus-5-5"] == pytest.approx(0.018)
    key = base64.b64encode(b"pk-lf-billflow-local:sk-lf-billflow-local").decode()
    assert set(Langfuse.calls) == {("/api/public/otel/v1/traces", f"Basic {key}", "4")}


def test_without_its_collector_config_nothing_goes_to_langfuse(
    monkeypatch: pytest.MonkeyPatch, langfuse: str
) -> None:
    off = ("-e", "OTELCOL_EXTRA_ARGS=", "-e", f"LANGFUSE_OTLP_ENDPOINT={langfuse}")
    process_a_bill_through_a_collector(monkeypatch, *off)
    assert Langfuse.calls == []
