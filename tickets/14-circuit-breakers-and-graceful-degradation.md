# ✨ [feature] resilience: circuit breakers and graceful degradation

## Problem
When the LLM provider or the MCP server is down, workers keep calling it, burn retries and stall every bill.

## Context
- **Where:** Dependency clients and the worker's job claiming
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Add a circuit breaker per dependency, hold jobs that need a dependency whose breaker is open, and let QR bills finish on the deterministic path.

## Details
Each dependency (the LLM provider and the MCP server) gets a circuit breaker. After repeated failures it opens: workers stop claiming jobs that need that dependency and the queue holds them. It then half-opens to probe, and closes when calls succeed again. While the LLM breaker is open, bills with a valid Swiss QR code still complete, with money fields from the QR code and the remaining fields left for review.

## Concept
Fail fast when a dependency is down instead of hammering it, and degrade to what still works.

## Acceptance Criteria
- [ ] A breaker opens on consecutive failures or on an error rate within a time window, with configurable thresholds
- [ ] Breaker state changes are logged and recorded as span events
- [ ] With the LLM stubbed as down, QR bills complete and other bills wait in the queue
- [ ] When the stub recovers, waiting jobs drain without manual action
- [ ] Tests cover the full cycle: closed, open, half-open, closed

## Risk
🟡 **Medium** · A wrong threshold could pause work needlessly.

## Blocked by
- #3 — builds on: Read money fields from Swiss QR codes
- #12 — builds on: Classify failures and retry with backoff

## How to test and validate

**Automated**
- State-machine tests: the breaker opens after the threshold, rejects calls fast while open, half-opens after the cool-down, and closes on success
- Integration test: with the LLM stub down, QR bills complete and other bills wait in the queue; with the stub back up, the queue drains

**Manual check**
1. Point the model client at an unreachable address
2. Send a QR bill and a non-QR bill: the QR bill completes with its money fields, and the other waits in `billflow jobs list`
3. Watch the breaker state change in the logs or the span events
4. Restore the address: the waiting job completes with no manual action

<!-- billflow-ticket: 14 · labels: feature -->
