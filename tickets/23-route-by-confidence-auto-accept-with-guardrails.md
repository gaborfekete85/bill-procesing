# ✨ [feature] routing: auto-accept confident bills with guardrails

## Problem
Every bill needs a manual review, even when it has a valid QR code from a known vendor.

## Context
- **Where:** A routing node, payables, configuration
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Auto-accept bills that meet strict, calibrated criteria; require a second approver above a set amount; add a global kill switch.

## Details
Bills that meet strict criteria skip review and go straight to payables: a valid QR code, or every critical field grounded, validated, above a confidence threshold and matching the vendor's known IBAN. The threshold comes from calibration data in the eval report. Above a configured amount, a second approver is required. One switch turns auto-accept off everywhere.

## Concept
Calibration and confidence routing, the trade-off between straight-through rate and risk, the four-eyes principle, and a kill switch.

## Acceptance Criteria
- [ ] The eval report shows accuracy per confidence bucket, and the threshold is set from it
- [ ] Auto-accepted bills show which criteria they met
- [ ] Bills above the configured amount need a second approver
- [ ] The kill switch sends every bill to review immediately
- [ ] Straight-through rate is exported as a metric

## Risk
🔴 **High** · Decides which bills skip human review.

## Blocked by
- #19 — builds on: Score the pipeline against a golden set
- #22 — builds on: Evidence-first review and audit log

## How to test and validate

**Automated**
- Routing tests over fixtures cover each combination of criteria and check auto-accept versus review
- Tests for the second-approver rule above the configured amount and for the kill switch
- The eval report includes the calibration table used to set the threshold

**Manual check**
1. Process a valid QR bill from a known vendor: it goes straight to payables and shows the criteria it met
2. Process a low-confidence bill: it goes to review
3. Process a bill above the configured amount: it needs a second approver
4. Turn on the kill switch: the next bill goes to review
5. Check the straight-through rate in Grafana

<!-- billflow-ticket: 23 · labels: feature,money -->
