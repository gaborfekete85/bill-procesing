# 13: Dead-letter queue and replay

**What to build:** A job that exhausts its retries, or fails with a permanent error, moves to a dead-letter queue together with its error class, attempt history, trace ID and references to its inputs. `billflow dlq list` shows these jobs, and `billflow dlq replay <id>` puts one back on the queue after a fix.

**Concept:** Poison messages and dead-letter queues. Failed work is parked where you can see it, instead of being lost or retried forever.

**Blocked by:** 12 (Classify failures and retry with backoff)

**Status:** ready-for-agent

- [ ] Exhausted and permanent failures land in the dead-letter queue with full context
- [ ] A replayed job goes back on the queue and can succeed
- [ ] Each dead-letter entry links to its trace in Grafana
- [ ] A test drives a job into the dead-letter queue, fixes the cause, replays it and sees it succeed

## How to test and validate

**Automated**
- A test drives a job into the dead-letter queue with a permanent error and checks the stored error class, attempt history, trace ID and input references
- Replay test: fix the fault, replay the job, and see it complete and leave the dead-letter queue

**Manual check**
1. Process a corrupt PDF; `billflow dlq list` shows it with its error class and a trace link
2. Open the trace link in Grafana
3. Fix the cause (swap in a good file or turn off fault injection), run `billflow dlq replay <id>`, and check that it completes
