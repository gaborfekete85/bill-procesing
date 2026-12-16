# ✨ [feature] queue: process bills through a durable job queue

## Problem
Polling waits for every LLM call to finish, and a crash in the middle loses the message being processed.

## Context
- **Where:** Ingestion, a new jobs table, worker processes, a new `billflow jobs list` command
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Make polling only record jobs, and run separate workers that claim jobs with row locking and a lease.

## Details
Polling now only records new messages as jobs in a Postgres jobs table. Separate worker processes claim jobs with row locking that skips rows already taken, then run the graph. Polling stays fast and never waits on an LLM. If a worker dies mid-job, the job becomes claimable again once its lease expires.

## Concept
Decoupling ingestion from processing (the inbox pattern). A queue absorbs bursts and outages, and workers can scale and crash independently of ingestion.

## Acceptance Criteria
- [ ] Ingestion writes the job row in the same transaction that records the message
- [ ] Several workers run at once without ever processing the same job twice
- [ ] A killed worker's job is picked up again after its lease expires
- [ ] `billflow jobs list` shows pending, running, done and failed jobs
- [ ] A message's trace continues across the queue, because trace context is stored with the job

## Risk
🟡 **Medium** · Changes how every bill is processed; schema change.

## Blocked by
- #9 — builds on: The same email never creates two bills (idempotency)

## How to test and validate

**Automated**
- Concurrency test: several workers and many jobs, and every job is processed exactly once
- Lease test: a worker claims a job and stops without finishing, and after the lease expires another worker completes it
- The trace ID before and after the queue is the same

**Manual check**
1. Start two workers in two terminals and send yourself several bills
2. `billflow jobs list` shows jobs moving from pending to running to done, split across both workers
3. Stop one worker with Ctrl+C in the middle of a job: after the lease, the other worker finishes it
4. In Grafana, that message's trace covers both ingestion and the worker

<!-- billflow-ticket: 11 · labels: feature -->
