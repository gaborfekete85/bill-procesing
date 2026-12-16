"""OpenTelemetry setup, spans and log export. Everything goes over OTLP to a Collector.

The Collector's address is OTEL_EXPORTER_OTLP_ENDPOINT (default http://localhost:4318), and
OTEL_SDK_DISABLED=true turns telemetry off.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.logs import LogRecord, SeverityNumber
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter

# Seconds one export may take, so that a Collector that is down hardly delays a command.
TIMEOUT = 2

_tracers: TracerProvider | None = None
_loggers: LoggerProvider | None = None

# The exporters print tracebacks when the Collector is down, between our JSON lines.
_library_log = logging.getLogger("opentelemetry")
_library_log.addHandler(logging.NullHandler())
_library_log.propagate = False


def configure(span_exporter: SpanExporter | None = None) -> None:
    global _tracers, _loggers
    resource = Resource.create({"service.name": "billflow"})
    _tracers = TracerProvider(resource=resource)
    exporter = span_exporter or OTLPSpanExporter(timeout=TIMEOUT)
    _tracers.add_span_processor(BatchSpanProcessor(exporter))
    _loggers = LoggerProvider(resource=resource)
    _loggers.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter(timeout=TIMEOUT)))


def shutdown() -> None:
    """Send what is still buffered."""
    global _tracers, _loggers
    if _tracers:
        _tracers.shutdown()
    if _loggers:
        _loggers.shutdown()
    _tracers = _loggers = None


@contextmanager
def span(
    name: str,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL,
    attributes: dict[str, str] | None = None,
) -> Iterator[trace.Span]:
    """A child of the active span. A failure records the error's type and nothing else."""
    tracer = (_tracers or trace.get_tracer_provider()).get_tracer("billflow")
    # The SDK would record the error's text, which can quote the email or the completion.
    with tracer.start_as_current_span(
        name,
        kind=kind,
        attributes=attributes,
        record_exception=False,
        set_status_on_exception=False,
    ) as current:
        try:
            yield current
        except Exception as error:
            current.set_status(trace.StatusCode.ERROR, type(error).__name__)
            raise


def trace_ids() -> dict[str, str | None]:
    context = trace.get_current_span().get_span_context()
    if not context.is_valid:
        return {"trace_id": None, "span_id": None}
    return {"trace_id": f"{context.trace_id:032x}", "span_id": f"{context.span_id:016x}"}


def send_log(line: str, level: str) -> None:
    """One already redacted log line; the SDK ties it to the active span."""
    if _loggers:
        number = SeverityNumber[level.replace("WARNING", "WARN").replace("CRITICAL", "FATAL")]
        record = LogRecord(body=line, severity_text=level, severity_number=number)
        _loggers.get_logger("billflow").emit(record)
