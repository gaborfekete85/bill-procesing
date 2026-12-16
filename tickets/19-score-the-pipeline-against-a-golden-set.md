# 19: Score the pipeline against a golden set

**What to build:** `billflow eval` runs the pipeline over a labelled golden set and writes a report: exact-match accuracy per field, the share of bills with every critical field right, classification precision and recall, cost and p95 latency per document, and pass^k over k repeated runs. It starts with synthetic fixtures: generated QR bills plus edge cases such as scans, multi-page PDFs, all four languages, reminders, credit notes, EUR bills, non-bills and phishing invoices. The first run is saved as the baseline.

**Concept:** Evals: a repeatable test for a non-deterministic system. Code graders come first; pass^k measures consistency; regression and capability sets play different roles.

**Blocked by:** 03 (Read money fields from Swiss QR codes), 04 (Classify messages and close non-bills)

**Status:** ready-for-agent

- [ ] The golden set format (input plus expected JSON) is documented and split into regression, capability and red-team sets
- [ ] Code graders use exact match for money fields and dates and normalised match for names
- [ ] The report is written as JSON and markdown, and the baseline is committed
- [ ] pass^k is computed with a configurable k
- [ ] Each eval run records the model and a fingerprint of the prompt it used

## How to test and validate

**Automated**
- Unit tests for the graders (exact match, normalised match) and for the pass^k calculation
- `billflow eval` runs in the test suite on a tiny set with a stubbed model and produces a report

**Manual check**
1. Run `billflow eval` on the synthetic set
2. Read the markdown report: per-field accuracy, critical-field rate, classification precision and recall, cost and latency
3. Break the prompt on purpose (for example, remove the IBAN instruction) and re-run: IBAN accuracy should drop, which proves the eval catches regressions
4. Run with k set to 3 and confirm pass^k is never higher than pass@k
