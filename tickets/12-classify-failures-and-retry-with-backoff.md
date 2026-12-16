# ✨ [feature] resilience: classify failures and retry with backoff

## Problem
Any failure ends the run, whether it was a short rate limit or a corrupt file, and nothing is retried.

## Context
- **Where:** Model, MCP and database clients; a new error taxonomy and retry policy
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Classify failures into error classes, retry only transient ones with exponential backoff and full jitter, and add timeouts and job deadlines.

## Details
Failures are sorted into error classes (transient, rate-limited, invalid model output, model refusal, permanent input, auth, bug), and the class decides what happens. Transient and rate-limited errors retry with exponential backoff and full jitter, honouring `Retry-After`. Permanent errors and bugs fail fast. Every external call has a timeout and every job has an overall deadline. Retries happen in one layer only, so the model SDK's built-in retries are switched off.

## Concept
Not every error deserves a retry. Retrying permanent errors wastes money, stacked retry layers multiply into retry storms, and jitter stops many workers from retrying in lockstep.

## Acceptance Criteria
- [ ] An error taxonomy maps exceptions and HTTP statuses to error classes, and retry policy (attempts, base delay, cap) is set per class in configuration
- [ ] Each retry attempt appears as its own span, tagged with its error class
- [ ] Model, MCP and database calls have timeouts, and a job past its deadline stops retrying
- [ ] Fault-injection tests simulate a 429, a 503, a timeout and a corrupt PDF, and check the expected outcome for each
- [ ] The SDK's own retries are off, and a test proves that only one layer retries

## Risk
🟡 **Medium** · A wrong classification could retry permanent errors or give up on transient ones.

## Blocked by
- #7 — builds on: Trace every bill with OpenTelemetry
- #11 — builds on: Process bills through a durable job queue

## How to test and validate

**Automated**
- Fault-injection tests for each error class (429 with `Retry-After`, 503, timeout, corrupt PDF, invalid model output, 401) check the number of attempts, that delays stay within jitter bounds, and the final state
- A fake clock keeps backoff from slowing the test suite down
- Counting calls at the HTTP layer proves that the SDK does not retry on its own
- A deadline test checks that a job past its deadline stops retrying

**Manual check**
1. Turn on fault injection for the model client (for example, 50% 503 responses) and process a few bills
2. In Grafana, open a trace and see the retry spans with their error class and growing delays
3. Process a corrupt PDF: it fails after one attempt with the permanent-input class
4. Set an invalid API key: you get the auth class and no retries

<!-- billflow-ticket: 12 · labels: feature -->
