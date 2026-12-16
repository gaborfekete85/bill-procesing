# 🧪 [tests] chaos: zero lost or duplicate bills under failure

## Problem
The reliability features are claimed but not proven under real failure conditions.

## Context
- **Where:** A new chaos test suite that runs against the local stack
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Add a one-command suite that kills workers, injects model errors, duplicates deliveries and takes MCP down, then checks every message reached a terminal state.

## Details
An automated suite runs the full stack and injects failures: workers killed mid-job, bursts of 429s and timeouts from the model, the same message delivered twice, and the MCP server taken down for a while. It passes only if every message ends in a terminal state, with no lost and no duplicate bills.

## Concept
Proving reliability instead of claiming it. This is the demo for the reliability part of the interview.

## Acceptance Criteria
- [ ] One command runs the chaos suite locally
- [ ] Scenarios: worker kill, model 429 and timeout bursts, duplicate delivery, MCP outage
- [ ] The suite asserts that messages in equal terminal states out, with zero duplicate bills
- [ ] A results summary is printed and saved, and the README explains each scenario

## Risk
🟢 **Low** · Test code only.

## Blocked by
- #13 — builds on: Dead-letter queue and replay
- #14 — builds on: Circuit breakers and graceful degradation
- #15 — builds on: Durable execution: resume interrupted runs and pause for review

## How to test and validate

**Automated**
- The chaos suite is the test: one command runs every scenario and prints pass or fail for each

**Manual check**
1. Run the chaos suite
2. Read the summary: for every scenario, messages in equal terminal states out, with zero duplicates
3. Run it twice in a row to make sure it is not flaky
4. Break something on purpose (for example, remove the idempotency key) and confirm the suite fails; this proves the suite really catches problems

<!-- billflow-ticket: 16 · labels: feature -->
