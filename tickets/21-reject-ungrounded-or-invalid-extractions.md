# 21: Reject ungrounded or invalid extractions

**What to build:** Extraction now returns an evidence quote from the source for every field. Code checks that each quote really appears in the document (grounding) and runs validators: IBAN checksum, QR reference check digit, due date on or after issue date, amount above zero, currency CHF or EUR, and agreement between QR and LLM values. On failure, extraction retries once with the validator's message; if it fails again, the bill is flagged for review with reason codes. These quality failures are counted as their own error kind.

**Concept:** Grounding and validation as the defence against hallucination, plus bounded self-correction (the evaluator-optimizer pattern).

**Blocked by:** 17 (Metrics: success rate and agent error rate), 19 (Score the pipeline against a golden set)

**Status:** ready-for-agent

- [ ] Every LLM-filled field has an evidence quote, and ungrounded fields are rejected
- [ ] Validators are plain functions with unit tests
- [ ] At most one corrective retry happens before the bill goes to review with reason codes
- [ ] Reason codes are shown on the review page
- [ ] Quality failures appear in the metrics under their own error kind
- [ ] The eval report compared with the baseline shows the effect

## How to test and validate

**Automated**
- Validator unit tests with valid and invalid IBANs, QR references, date pairs, amounts and currencies
- Grounding test: an evidence quote that is not in the document is rejected
- Self-correction tests: a stub that returns an invalid then a valid answer causes exactly one retry; invalid twice sends the bill to review with reason codes
- The eval report is compared with the baseline

**Manual check**
1. Process a bill and look at the evidence quote stored for each field
2. Use a stubbed model that invents an IBAN: the bill lands in review, and the reason code shows on the page
3. Run `billflow eval` and compare the report with the baseline
4. In Grafana, check that quality failures appear under their own error kind
