# ✨ [feature] metrics: success rate and agent error rate

## Problem
Nothing says whether the system is healthy: there is no success rate, no agent error rate and no cost per bill.

## Context
- **Where:** OpenTelemetry metrics, exported through the Collector to Prometheus
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Export the metric catalogue from the design doc and check in the queries for success rate and agent error rate.

## Details
The app exports metrics through the OpenTelemetry Collector to Prometheus: messages ingested, job outcomes (approved, rejected, not a bill, waiting for review, failed), agent runs by status and error class, step duration histograms, GenAI token usage and model call duration, cost, retries by dependency and error class, breaker state, dead-letter queue depth and review queue age. Success rate and agent error rate are queries over these metrics.

## Concept
Service-level indicators: measure outcomes per stage, not just uptime. Agent errors are split into kinds (technical now; quality errors arrive in ticket 21), and label cardinality stays low.

## Acceptance Criteria
- [ ] Every metric from the design doc's catalogue that the system can already produce is exported
- [ ] Queries for success rate and agent error rate are checked into the repo
- [ ] Agent error metrics carry an error-kind label
- [ ] No message IDs, bill IDs or email addresses are used as labels, and a test checks the label sets
- [ ] All metrics can be explored in Grafana

## Risk
🟢 **Low** · Additive; label cardinality is guarded by a test.

## Blocked by
- #7 — builds on: Trace every bill with OpenTelemetry
- #12 — builds on: Classify failures and retry with backoff

## How to test and validate

**Automated**
- With an in-memory metric reader, processing fixtures increments the expected counters with the expected labels
- A cardinality test allows only the approved label keys
- A smoke test runs the success-rate and agent-error-rate queries against a local Prometheus and gets a number back

**Manual check**
1. Process a mix of bills, non-bills and one corrupt PDF
2. In Grafana Explore with Prometheus, run the success-rate and agent-error-rate queries
3. Check the numbers by hand against `billflow jobs list`

<!-- billflow-ticket: 17 · labels: feature -->
