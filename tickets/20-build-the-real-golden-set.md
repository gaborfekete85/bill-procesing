# 🧪 [tests] evals: build the real golden set from 50 bills

## Problem
Synthetic fixtures do not show how the pipeline does on real bills from real vendors.

## Context
- **Where:** Golden set (regression, capability and red-team sets), a labelling helper
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)
- **Needs a person:** Gabor collects, anonymises and labels the bills. An agent can build the labelling helper and the anonymisation check.

## Fix
Collect, anonymise and label 50 real bills with a helper that pre-fills fields, then re-run the eval.

## Details
Gabor collects 50 real bills from his mailbox, anonymises them, labels the expected values with a small labelling helper, and adds them to the golden set. The eval report is then re-run on the combined set.

## Concept
Real data beats synthetic data, and written labelling rules matter as much as the labels.

## Acceptance Criteria
- [ ] 50 real bills are anonymised, with names, addresses and account numbers replaced consistently
- [ ] A labelling helper pre-fills fields from the current pipeline so Gabor only corrects them
- [ ] A datasheet records sources, labelling rules and known gaps
- [ ] The eval report is re-run on the combined set and committed

## Risk
🟡 **Medium** · Real personal data; anonymisation is checked before anything is committed.

## Blocked by
- #19 — builds on: Score the pipeline against a golden set

## How to test and validate

**Automated**
- An anonymisation check scans the golden set for real IBANs, email addresses and names from a deny-list, and fails if any remain
- Every labelled file validates against the golden-set schema

**Manual check**
1. Spot-check 10 labelled bills against the originals
2. Review every case where your label differs from the pipeline's pre-fill, and decide which is right
3. Re-run `billflow eval` on the combined set and commit the report

<!-- billflow-ticket: 20 · labels: feature -->
