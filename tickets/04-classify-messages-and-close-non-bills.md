# ✨ [feature] classify: label messages and close non-bills

## Problem
Every message goes to extraction, so newsletters and receipts waste model calls and can turn into fake bills.

## Context
- **Where:** A classify node before extraction, a new `billflow messages list` command
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Add a classify node with a fixed label set and language detection, and route not-a-bill messages to a closed state.

## Details
A classify node runs before extraction and labels each message as bill, payment reminder, receipt, credit note or not-a-bill, plus its language (German, French, Italian or English). Not-a-bill messages are stored with that label and skip extraction. `billflow bills list` shows only bills; `billflow messages list` shows every message with its label.

## Concept
Routing. One cheap classification step sends each input down the right path, which saves cost and keeps the extraction prompt focused on one job.

## Acceptance Criteria
- [ ] Classification uses structured output with a fixed set of labels
- [ ] Not-a-bill messages never reach the extraction node
- [ ] Classification can use a cheaper model than extraction, chosen in configuration
- [ ] Fixtures cover every label and every language, and tests check the routing
- [ ] The conditional edge is visible in a rendered diagram of the graph

## Risk
🟢 **Low** · Additive routing step with its own tests.

## Blocked by
- #1 — builds on: Process one bill from an email file end to end

## How to test and validate

**Automated**
- Parametrised tests over fixtures for every label and every language check the predicted label (stubbed model for routing tests; a separate, small live-model smoke test)
- A spy on the extractor proves that a not-a-bill message never triggers an extraction call

**Manual check**
1. Process a newsletter, a receipt and a German bill
2. `billflow messages list` shows the right label and language for each
3. Only the bill appears in `billflow bills list`
4. Render the graph diagram and check that the conditional edge after classification is there

<!-- billflow-ticket: 04 · labels: feature -->
