# ✨ [feature] pipeline: process one bill from an email file end to end

## Problem
There is no way yet to turn a bill email into structured payment data. Every amount, IBAN and due date has to be read and typed by hand.

## Context
- **Where:** New `billflow process` and `billflow bills list` commands, a LangGraph pipeline (load, extract, save), Postgres in Docker Compose
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Add a LangGraph pipeline that sends the email text to an LLM with a typed bill schema and stores the result in Postgres, plus the `process` and `bills list` commands.

## Details
Running `billflow process <file.eml>` reads a saved bill email, sends its text (body plus the text of its PDF attachment) to an LLM, gets back a typed bill (vendor, invoice number, issue date, due date, amount, currency, IBAN, payment reference) and stores it in Postgres. `billflow bills list` prints the stored bills. The pipeline is a LangGraph graph of small nodes (load, extract, save), so later tickets add nodes instead of rewriting it.

Happy path only: no retries, no validation, no logging beyond printing. If something fails the run may crash, and that is intentional; later tickets add each safeguard one at a time.

## Concept
Typed LLM output and the workflow shape. The model fills a schema (structured output) instead of returning free text, so everything after it is ordinary typed code. The graph is a fixed workflow, not a free-roaming agent: each node is a small function you can test on its own.

## Acceptance Criteria
- [ ] `docker compose up -d` starts Postgres, and `billflow process` on a sample bill email stores one bill with every field filled
- [ ] `billflow bills list` shows vendor, amount, currency, due date and IBAN for each stored bill
- [ ] The model sits behind one extractor interface with a single hosted-model adapter, so another model can be added without touching the graph
- [ ] Each node has a unit test with a stubbed model, and one integration test runs the whole graph on a fixture email
- [ ] The README explains how to run it

## Risk
🟡 **Medium** · Sets the code layout every later ticket builds on, and may come close to the 400-line limit.

## Blocked by
- None.

## How to test and validate

**Automated**
- `uv run pytest` passes: unit tests for each node with a stubbed model, plus the integration test that runs the whole graph on a fixture email
- A schema test checks that the extractor's output parses into the bill model with correct types (dates as dates, amount as a decimal, not a float)

**Manual check**
1. Start the dependencies with `docker compose up -d`
2. Save a real bill email from Gmail as an `.eml` file (Gmail: "Download message") and run `billflow process` on it
3. Run `billflow bills list` and compare vendor, amount, due date and IBAN with the PDF by eye
4. Open Postgres with `psql` and confirm there is exactly one row with every field filled

<!-- billflow-ticket: 01 · labels: feature -->
