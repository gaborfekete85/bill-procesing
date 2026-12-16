# ✨ [feature] quality: measure silent errors with audit sampling

## Problem
Wrong values in auto-accepted bills are never seen, so the most dangerous error rate is unknown.

## Context
- **Where:** Routing, the review queue, the quality dashboard
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Send a random sample of auto-accepted bills to review as audits, and report the silent-error rate with an alert.

## Details
Each week a random 2% to 5% of auto-accepted bills are sent to review as audits. Errors found there give the silent-error rate, which appears on the quality dashboard with an alert. Audit findings are exported to the golden set.

## Concept
Silent errors are the metric that matters most when money is involved, so measure them directly instead of guessing.

## Acceptance Criteria
- [ ] The sampling rate is configurable, and sampled bills are marked as audits
- [ ] A silent-error rate metric and a dashboard panel exist
- [ ] An alert fires when the silent-error rate exceeds its SLO
- [ ] Audit corrections export into the golden set

## Risk
🟢 **Low** · Adds review load only.

## Blocked by
- #18 — builds on: Dashboards and SLO alerts
- #23 — builds on: Route by confidence: auto-accept with guardrails

## How to test and validate

**Automated**
- With a fixed random seed, sampling selects the configured share of auto-accepted bills
- The silent-error rate is computed correctly from audit outcomes

**Manual check**
1. Set the sampling rate to 100% temporarily, auto-accept a few bills, and confirm they appear as audits
2. Correct one field in an audit: the silent-error rate on the dashboard rises above zero
3. Lower the SLO threshold temporarily and check that the alert arrives
4. Export the audit corrections into the golden set

<!-- billflow-ticket: 26 · labels: feature -->
