# ✨ [feature] resilience: dead-letter queue and replay

## Problem
Jobs that keep failing disappear into logs, with no list to review and no way to re-run them after a fix.

## Context
- **Where:** Worker, a new dead-letter table, new `billflow dlq list` and `billflow dlq replay` commands
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Move exhausted or permanently failed jobs to a dead-letter queue with full context, and add list and replay commands.

## Details
A job that exhausts its retries, or fails with a permanent error, moves to a dead-letter queue together with its error class, attempt history, trace ID and references to its inputs. `billflow dlq list` shows these jobs, and `billflow dlq replay <id>` puts one back on the queue after a fix.

## Concept
Poison messages and dead-letter queues. Failed work is parked where you can see it, instead of being lost or retried forever.

## Acceptance Criteria
- [ ] Exhausted and permanent failures land in the dead-letter queue with full context
- [ ] A replayed job goes back on the queue and can succeed
- [ ] Each dead-letter entry links to its trace in Grafana
- [ ] A test drives a job into the dead-letter queue, fixes the cause, replays it and sees it succeed

## Risk
🟢 **Low** · Additive; replay reuses the normal job path.

## Blocked by
- #12 — builds on: Classify failures and retry with backoff

## How to test and validate

**Automated**
- A test drives a job into the dead-letter queue with a permanent error and checks the stored error class, attempt history, trace ID and input references
- Replay test: fix the fault, replay the job, and see it complete and leave the dead-letter queue

**Manual check**
1. Process a corrupt PDF; `billflow dlq list` shows it with its error class and a trace link
2. Open the trace link in Grafana
3. Fix the cause (swap in a good file or turn off fault injection), run `billflow dlq replay <id>`, and check that it completes

<!-- billflow-ticket: 13 · labels: feature -->
