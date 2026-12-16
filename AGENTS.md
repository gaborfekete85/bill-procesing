# AGENTS.md: BillFlow

BillFlow turns bill emails into validated, human-approved payables. It is built ticket by ticket, and each ticket teaches one production AI-engineering concept.

## Layout

- `src/billflow/`: the application package; the CLI entry point is `billflow`
- `tests/`: pytest tests
- `tickets/`: g-stack tickets in build order; ticket `NN` is GitHub issue `#NN`
- `docs/`: the architecture and best-practices design doc
- `scripts/`: repo tooling (for example, filing tickets as issues)
- `.g-stack/config.json`: verify commands and merge policy

## Commands

```bash
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

## Rules

- Build only what the ticket asks. Tickets 01 to 05 are the happy path and deliberately have no retries, validation or structured logging. Later tickets add each concept; never add a later ticket's safeguard early.
- Python 3.12, fully typed (mypy strict). Pipeline nodes are small functions with their own unit tests; the graph only wires them together.
- Every LLM call goes through the extractor interface. Unit tests use a stubbed model and never call a real model or Gmail; live tests are marked and skipped by default.
- Never commit secrets (`.env`), real bills or personal data (`private/`), or payment exports (`exports/`).
- Nothing in BillFlow moves money. The system extracts, validates, queues for approval and exports; a person approves.
- Keep each pull request under 400 changed lines; split the work otherwise.
- Use the design doc's vocabulary: message, bill, payables, review queue, golden set, evidence.
