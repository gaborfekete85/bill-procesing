# ✨ [feature] logging: structured JSON log events with redaction

## Problem
The pipeline prints free text, so failures cannot be searched or counted, and printed values could expose IBANs and email addresses.

## Context
- **Where:** Every pipeline node and the CLI's logging setup
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Replace prints with named JSON log events that carry IDs, and add a redaction step that masks IBANs and hashes email addresses.

## Details
Every pipeline step writes JSON log events instead of print statements. Each event has a stable name (for example `message.received`, `extraction.completed`, `bill.approved`), a level, a timestamp, the service name and the relevant IDs (message, bill, node). IBANs are masked to their last four characters and email addresses are hashed before anything is logged.

## Concept
Logs are data for machines first. Named events with fields can be filtered and counted; sentences cannot. Telemetry must never leak personal or payment data.

## Acceptance Criteria
- [ ] Print-based output in the pipeline is replaced by structured log events (CLI output meant for the user may stay)
- [ ] Every event has a stable name and machine-readable fields
- [ ] A redaction step masks IBANs and hashes email addresses, and a test asserts that a sample IBAN never appears in log output
- [ ] The log level is configurable and debug detail is off by default
- [ ] The README lists the event names and what each one means

## Risk
🟢 **Low** · No behaviour change; a redaction test guards against leaks.

## Blocked by
- #1 — builds on: Process one bill from an email file end to end

## How to test and validate

**Automated**
- A test captures log output during a pipeline run and asserts that every line is valid JSON with an event name, level and timestamp
- Redaction test: process a fixture containing a known IBAN and email address, and assert that neither appears in the captured logs while their masked forms do
- A test checks that the configured log level is honoured

**Manual check**
1. Run `billflow process` and filter the output with `jq` for `extraction.completed` events
2. `grep` the output for the bill's full IBAN: only the last four characters may appear
3. Switch the level to debug and confirm the extra events appear

<!-- billflow-ticket: 06 · labels: feature -->
