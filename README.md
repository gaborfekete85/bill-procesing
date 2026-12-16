# BillFlow

BillFlow watches a Gmail inbox, picks up incoming bills, extracts the payment data with an LLM, checks it, and queues each bill for a person to approve. It never pays anything itself.

It is built to show production AI-engineering practice step by step: a plain happy path first, then one concept per ticket (logging, tracing, retries, evals, guardrails and more).

## Run the checks

Needs [uv](https://docs.astral.sh/uv/). From the repo root:

```bash
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run billflow --version
```

These are the same checks g-stack runs before and after every ticket.

## Configuration

Copy `.env.example` to `.env` and fill it in. `.env` is git-ignored.

## Where things are

| Path | What |
|---|---|
| `src/billflow/` | The application |
| `tests/` | Tests |
| `tickets/` | One ticket per file, in g-stack format, in build order |
| `docs/` | The architecture and best-practices design doc |
| `.g-stack/config.json` | g-stack settings: verify commands and merge policy |
