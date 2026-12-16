# BillFlow

BillFlow watches a Gmail inbox, picks up incoming bills, extracts the payment data with an LLM, checks it, and queues each bill for a person to approve. It never pays anything itself.

It is built to show production AI-engineering practice step by step: a plain happy path first, then one concept per ticket (logging, tracing, retries, evals, guardrails and more).

## Process a bill

Needs [uv](https://docs.astral.sh/uv/), Docker and an Anthropic API key. From the repo root:

```bash
uv sync
cp .env.example .env        # then set LLM_API_KEY
docker compose up -d        # Postgres on localhost:5432, Grafana on :3000, Langfuse on :3001
uv run --env-file .env billflow process tests/fixtures/sample_bill.eml
uv run --env-file .env billflow bills list
uv run --env-file .env billflow messages list
```

In Gmail, "Download message" saves a real bill as an `.eml` file. Keep it in `private/`, which git ignores. Its text and the text of its PDF attachments are sent to the model provider.

This is the happy path: nothing is retried or validated yet, processing a file twice stores two bills, and you should compare each bill with its PDF.

## Review and export

```bash
uv run --env-file .env billflow review    # then open http://127.0.0.1:8000
uv run --env-file .env billflow export    # writes exports/payables-<time>.csv
```

Every bill waits on the review page until you approve or reject it. You can correct any field before approving. Approved bills appear under Payables, and `export` writes each of them to a CSV file once. BillFlow pays nothing. The page has no login, so it only listens on this machine.

## The workflow

A small model first labels each message as bill, payment reminder, receipt, credit note or not a bill, in German, French, Italian or English. Only bills and reminders go on to extraction; the others are kept in `messages list` and closed. `CLASSIFY_MODEL` chooses the classifying model. A dotted line is a conditional edge.

```mermaid
graph TD;
	__start__ --> load;
	classify -. &nbsp;closed&nbsp; .-> __end__;
	classify -. &nbsp;payable&nbsp; .-> decode_qr;
	decode_qr --> extract;
	extract --> save;
	load --> classify;
	save --> __end__;
```

## Logs

BillFlow writes one JSON object per line to stderr, so what a command prints for you stays on stdout. Every event has `timestamp`, `level`, `service`, `event`, `trace_id` and `span_id`. IBANs are masked to their last four characters and email addresses are hashed before anything is written.

```bash
uv run --env-file .env billflow process tests/fixtures/sample_bill.eml 2>&1 >/dev/null |
  jq 'select(.event == "extraction.completed")'
```

`LOG_LEVEL` sets the level (default `info`); `debug` adds the debug events. `message_id` is derived from the file's content, so one `.eml` file keeps its id across runs.

| Event | Level | Meaning | Fields |
|---|---|---|---|
| `message.received` | info | An email was read | `node`, `message_id`, `sender` |
| `message.classified` | info | The message was labelled and stored | `node`, `message_id`, `label`, `language` |
| `qr.decoded` | info | The PDFs were searched for a Swiss QR code | `node`, `message_id`, `found` |
| `extraction.requested` | debug | The model is about to be asked for fields | `node`, `message_id`, `fields` |
| `extraction.completed` | info | All payment data of the bill was read | `node`, `message_id`, `iban`, `from_qr` |
| `bill.saved` | info | The bill is in the review queue | `node`, `message_id`, `bill_id` |
| `node.started` | debug | A pipeline step began | `node`, `message_id` |
| `node.failed` | error | A pipeline step raised an error | `node`, `message_id`, `error` |
| `bill.approved` | info | A person approved a bill | `bill_id`, `changed` |
| `bill.rejected` | info | A person rejected a bill | `bill_id` |
| `payables.exported` | info | Approved bills were written to a CSV file | `count`, `file` |

`message_id` is `null` on the `load` step's `node.started` and `node.failed`, which come before the file is read.

## Traces

Each message is one trace: a `process.message` root, a `node.<name>` span per step and a `chat <model>` span per model call with `gen_ai.*` attributes, never the prompt or completion. Traces and redacted logs go over OTLP to the Collector at `OTEL_EXPORTER_OTLP_ENDPOINT` (default `http://localhost:4318`); while it is down commands still succeed, and that telemetry is lost silently. In Grafana (http://localhost:3000), open Explore, Tempo, search for service `billflow`, and use "Related logs" to jump to Loki.

## Model calls and cost

The Collector also sends each message's root span and model calls to a self-hosted Langfuse (http://localhost:3001, `local@billflow.test` / `billflow-local`); its first start takes a few minutes. A bill is one trace: take `trace_id` from its `bill.saved` log line and open that trace in the BillFlow project. Each call shows its model, tokens, latency and cost.

The cost is set on the span as `gen_ai.usage.cost`, from the list prices in `src/billflow/telemetry/prices.toml`. A model that is not listed there gets none from BillFlow, so check the table when you change `CLASSIFY_MODEL` or a price changes.

To turn Langfuse off, remove `OTELCOL_EXTRA_ARGS` from `otel-lgtm` in `docker-compose.yml` and run `docker compose up -d otel-lgtm`. The application does not change. The Langfuse containers can then be stopped. The passwords and keys in `compose.langfuse.yaml` and `otelcol/langfuse.yaml` are for this machine only.

## Run the checks

Needs [uv](https://docs.astral.sh/uv/). From the repo root:

```bash
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run billflow --version
```

These are the same checks g-stack runs before and after every ticket.

The Postgres tests are skipped by default. They drop and recreate the `bills` table and add to `messages`, so point them at a database you can lose:

```bash
docker compose exec postgres createdb -U billflow billflow_test
BILLFLOW_TEST_DATABASE_URL=postgresql://billflow:billflow@localhost:5432/billflow_test uv run pytest
```

`BILLFLOW_DOCKER=1 uv run pytest tests/test_collector.py` checks the Collector configuration with the real Collector, and needs only Docker.

Adding `BILLFLOW_LIVE=1` and `LLM_API_KEY` also runs the tests against the real models.

## Configuration

Copy `.env.example` to `.env` and fill it in. `.env` is git-ignored. Pass it to a command with `uv run --env-file .env`.

## Where things are

| Path | What |
|---|---|
| `src/billflow/` | The application |
| `tests/` | Tests |
| `tickets/` | One ticket per file, in g-stack format, in build order |
| `docs/` | The architecture and best-practices design doc |
| `.g-stack/config.json` | g-stack settings: verify commands and merge policy |
