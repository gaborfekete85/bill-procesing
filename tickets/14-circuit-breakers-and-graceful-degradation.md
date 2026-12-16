# 14: Circuit breakers and graceful degradation

**What to build:** Each dependency (the LLM provider and the MCP server) gets a circuit breaker. After repeated failures it opens: workers stop claiming jobs that need that dependency and the queue holds them. It then half-opens to probe, and closes when calls succeed again. While the LLM breaker is open, bills with a valid Swiss QR code still complete, with money fields from the QR code and the remaining fields left for review.

**Concept:** Fail fast when a dependency is down instead of hammering it, and degrade to what still works.

**Blocked by:** 03 (Read money fields from Swiss QR codes), 12 (Classify failures and retry with backoff)

**Status:** ready-for-agent

- [ ] A breaker opens on consecutive failures or on an error rate within a time window, with configurable thresholds
- [ ] Breaker state changes are logged and recorded as span events
- [ ] With the LLM stubbed as down, QR bills complete and other bills wait in the queue
- [ ] When the stub recovers, waiting jobs drain without manual action
- [ ] Tests cover the full cycle: closed, open, half-open, closed

## How to test and validate

**Automated**
- State-machine tests: the breaker opens after the threshold, rejects calls fast while open, half-opens after the cool-down, and closes on success
- Integration test: with the LLM stub down, QR bills complete and other bills wait in the queue; with the stub back up, the queue drains

**Manual check**
1. Point the model client at an unreachable address
2. Send a QR bill and a non-QR bill: the QR bill completes with its money fields, and the other waits in `billflow jobs list`
3. Watch the breaker state change in the logs or the span events
4. Restore the address: the waiting job completes with no manual action
