# ✨ [feature] evals: score the pipeline against a golden set

## Problem
There is no way to know how accurate extraction is, or whether a change made it worse.

## Context
- **Where:** A new `billflow eval` command, golden set folders, an eval report
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Add an eval command that runs the pipeline over labelled fixtures, grades fields with code, and writes a report with a committed baseline.

## Details
`billflow eval` runs the pipeline over a labelled golden set and writes a report: exact-match accuracy per field, the share of bills with every critical field right, classification precision and recall, cost and p95 latency per document, and pass^k over k repeated runs. It starts with synthetic fixtures: generated QR bills plus edge cases such as scans, multi-page PDFs, all four languages, reminders, credit notes, EUR bills, non-bills and phishing invoices. The first run is saved as the baseline.

## Concept
Evals: a repeatable test for a non-deterministic system. Code graders come first; pass^k measures consistency; regression and capability sets play different roles.

## Acceptance Criteria
- [ ] The golden set format (input plus expected JSON) is documented and split into regression, capability and red-team sets
- [ ] Code graders use exact match for money fields and dates and normalised match for names
- [ ] The report is written as JSON and markdown, and the baseline is committed
- [ ] pass^k is computed with a configurable k
- [ ] Each eval run records the model and a fingerprint of the prompt it used

## Risk
🟢 **Low** · Tooling only; runtime behaviour does not change.

## Blocked by
- #3 — builds on: Read money fields from Swiss QR codes
- #4 — builds on: Classify messages and close non-bills

## How to test and validate

**Automated**
- Unit tests for the graders (exact match, normalised match) and for the pass^k calculation
- `billflow eval` runs in the test suite on a tiny set with a stubbed model and produces a report

**Manual check**
1. Run `billflow eval` on the synthetic set
2. Read the markdown report: per-field accuracy, critical-field rate, classification precision and recall, cost and latency
3. Break the prompt on purpose (for example, remove the IBAN instruction) and re-run: IBAN accuracy should drop, which proves the eval catches regressions
4. Run with k set to 3 and confirm pass^k is never higher than pass@k

<!-- billflow-ticket: 19 · labels: feature -->
