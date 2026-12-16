# ✨ [feature] tracing: one OpenTelemetry trace per bill

## Problem
When a bill is slow or fails, there is no way to see which step took the time or where it broke.

## Context
- **Where:** Pipeline nodes, the model client, OpenTelemetry setup, Docker Compose (grafana/otel-lgtm)
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Instrument the pipeline with OpenTelemetry (a span per node, GenAI spans for model calls), add trace IDs to logs, and send telemetry to a local Collector.

## Details
Each processed message produces one OpenTelemetry trace: a root span for the message, one span per graph node, and a GenAI span for each model call carrying model name, token counts and finish reason under the `gen_ai.*` semantic conventions. Log events from ticket 06 carry the trace ID and span ID. All telemetry goes to an OpenTelemetry Collector; locally that is the `grafana/otel-lgtm` container in Docker Compose. Opening a bill's trace in Grafana shows its full path and timing.

## Concept
Distributed tracing. A trace is one request's story as a tree of timed spans, and the trace ID ties logs, spans and later metrics together. The GenAI conventions are still at Development status, so their attribute names live in one place.

## Acceptance Criteria
- [ ] One trace per message with a span per node, visible in Grafana (Tempo)
- [ ] Model-call spans carry `gen_ai` attributes for provider, model, input and output tokens and finish reason, named in one module
- [ ] Prompt and completion content is not captured in spans
- [ ] Every log line includes trace_id and span_id, and Grafana can jump from a trace to its logs (Loki)
- [ ] The app sends telemetry only to the Collector; there is no vendor SDK in pipeline code

## Risk
🟢 **Low** · Telemetry only; processing must keep working when the Collector is down.

## Blocked by
- #6 — builds on: Structured logging

## How to test and validate

**Automated**
- Tests use an in-memory span exporter to check one trace per message, one span per node, `gen_ai` attributes on the model span, and no prompt or completion content
- A test checks that log records carry the trace ID of the active span

**Manual check**
1. Run `docker compose up -d` (with the otel-lgtm container) and open Grafana at localhost:3000
2. Process a bill, then find its trace under Explore, Tempo: one span per node, and token counts on the model call
3. Jump from the trace to its logs in Loki
4. Stop the Collector and process another bill: processing must still succeed, because losing telemetry should never break the app

<!-- billflow-ticket: 07 · labels: feature -->
