# ✨ [feature] workflow: durable execution and review pauses

## Problem
A crash mid-run repeats finished steps, including paid model calls, and bills waiting for review do not survive a restart.

## Context
- **Where:** The LangGraph graph, a Postgres checkpointer, the review page
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Compile the graph with a Postgres checkpointer keyed by job ID, and make review a LangGraph interrupt that the review page resumes.

## Details
The LangGraph graph runs with a Postgres checkpointer. A run that crashes mid-way resumes from its last completed node instead of starting over. The review step becomes a real pause (LangGraph `interrupt()`) that survives restarts and deploys, and approving a bill on the review page resumes its run.

## Concept
Durable execution. State is saved after each step, so long or interrupted workflows continue where they stopped. Also learn its limit: the run itself still lives inside one process, which is the case for a workflow engine such as Temporal later.

## Acceptance Criteria
- [ ] The graph is compiled with a Postgres checkpointer, and the thread ID is the job ID
- [ ] Killing a worker after extraction and restarting it does not call the model again
- [ ] Review is an interrupt, and the review page resumes the thread with the reviewer's decision
- [ ] Bills waiting for review survive a full restart of all services
- [ ] The README explains what checkpointing does not cover

## Risk
🟡 **Medium** · Changes how runs start and resume.

## Blocked by
- #5 — builds on: Review and approve bills, export payables
- #11 — builds on: Process bills through a durable job queue

## How to test and validate

**Automated**
- Kill-and-resume test: stop the run after extraction, resume it, and check that the model was called exactly once
- A review pause survives a restart of the application process, and resuming with an approval carries the bill through to payables

**Manual check**
1. Process a bill and leave it waiting for review
2. Restart everything (`docker compose restart` and the workers)
3. The bill is still on the review page, and approving it completes the run
4. Kill a worker right after extraction (use a debug pause flag), restart it, and check in Langfuse that the bill has only one model call

<!-- billflow-ticket: 15 · labels: feature -->
