# 04: Classify messages and close non-bills

**What to build:** A classify node runs before extraction and labels each message as bill, payment reminder, receipt, credit note or not-a-bill, plus its language (German, French, Italian or English). Not-a-bill messages are stored with that label and skip extraction. `billflow bills list` shows only bills; `billflow messages list` shows every message with its label.

**Concept:** Routing. One cheap classification step sends each input down the right path, which saves cost and keeps the extraction prompt focused on one job.

**Blocked by:** 01 (Process one bill from an email file end to end)

**Status:** ready-for-agent

- [ ] Classification uses structured output with a fixed set of labels
- [ ] Not-a-bill messages never reach the extraction node
- [ ] Classification can use a cheaper model than extraction, chosen in configuration
- [ ] Fixtures cover every label and every language, and tests check the routing
- [ ] The conditional edge is visible in a rendered diagram of the graph

## How to test and validate

**Automated**
- Parametrised tests over fixtures for every label and every language check the predicted label (stubbed model for routing tests; a separate, small live-model smoke test)
- A spy on the extractor proves that a not-a-bill message never triggers an extraction call

**Manual check**
1. Process a newsletter, a receipt and a German bill
2. `billflow messages list` shows the right label and language for each
3. Only the bill appears in `billflow bills list`
4. Render the graph diagram and check that the conditional edge after classification is there
