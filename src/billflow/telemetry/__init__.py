"""OpenTelemetry setup."""

from opentelemetry.sdk.trace.export import SpanExporter


def configure(span_exporter: SpanExporter | None = None) -> None:
    pass


def shutdown() -> None:
    pass
