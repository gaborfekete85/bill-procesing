# ✨ [feature] models: shadow-run candidate models on live traffic

## Problem
A new model can only be judged on the golden set, not on the bills that actually arrive.

## Context
- **Where:** Workers, a shadow results store, a disagreement report
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Run a candidate model on a share of live bills without using its output, and report per-field disagreements.

## Details
A candidate model processes a share of live bills in parallel with production. Its output is stored but never used. A disagreement report lists the fields where the candidate and production differ, for manual review before promoting the candidate.

## Concept
Shadow mode and canary releases before promoting a model.

## Acceptance Criteria
- [ ] The shadow share is configurable
- [ ] Shadow results never affect bills or payables
- [ ] A disagreement report is produced per field
- [ ] Shadow cost is tracked separately from production cost

## Risk
🟢 **Low** · Shadow results never affect bills.

## Blocked by
- #11 — builds on: Process bills through a durable job queue
- #28 — builds on: Compare models on the golden set, including local Qwen

## How to test and validate

**Automated**
- Shadow output is never written to bills or payables
- The disagreement report is generated correctly from fixtures

**Manual check**
1. Set the shadow share to 100% with a candidate model and process several bills
2. Production results are unchanged, and shadow results are stored separately
3. Read the disagreement report and check a few differences by hand
4. Shadow cost shows separately on the cost dashboard

<!-- billflow-ticket: 31 · labels: feature -->
