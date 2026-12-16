# ✨ [feature] ingest: Gmail push via Pub/Sub with a sweep safety net

## Problem
Polling adds delay and wasted calls, while Gmail can announce new mail within seconds.

## Context
- **Where:** A webhook endpoint, a Pub/Sub subscription, the history cursor, sweep and reconciliation jobs
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)
- **Needs a person:** Gabor creates the Google Cloud project, the Pub/Sub topic and the OAuth client. Keep this card out of Ready until that is done.

## Fix
Receive Gmail push notifications through Pub/Sub, fetch changes from the stored historyId, keep a sweep for missed pushes, and renew the watch daily.

## Details
Gmail's watch publishes mailbox changes to a Google Cloud Pub/Sub topic. A webhook receives each notification, fetches new messages through Gmail history from the stored historyId, and creates jobs. A scheduled sweep catches missed notifications, the watch is renewed daily, its expiry is a metric with an alert, and a daily reconciliation report compares Gmail with processed messages. MCP polling stays available as an alternative source.

Needs Gabor to create the Google Cloud project, the Pub/Sub topic and the OAuth client; the rest can be built by an agent.

## Concept
Push versus poll, cursors, and reconciliation. Google warns that notifications can be delayed or dropped, so a push design always needs a safety net.

## Acceptance Criteria
- [ ] Gabor has created the Google Cloud project, Pub/Sub topic and OAuth client
- [ ] A Pub/Sub message is acknowledged only after its job is committed
- [ ] The historyId cursor is stored, and a cursor that is too old triggers a full resync
- [ ] The watch is renewed daily, with an expiry metric and an alert
- [ ] The reconciliation report lists any gap between Gmail and processed messages

## Risk
🟡 **Medium** · Needs Google Cloud setup and OAuth.

## Blocked by
- #11 — builds on: Process bills through a durable job queue
- #18 — builds on: Dashboards and SLO alerts

## How to test and validate

**Automated**
- Webhook tests with sample Pub/Sub payloads: a simulated database failure means the message is not acknowledged
- Cursor tests: the normal path, and a cursor that is too old triggering a full resync
- The watch renewal job is tested with a fake clock

**Manual check**
1. Send yourself a bill: it appears within seconds, with no polling
2. Stop the webhook for a few minutes, send a bill, and restart: the sweep picks it up
3. Check the watch expiry metric in Grafana
4. Read the daily reconciliation report: zero gaps

<!-- billflow-ticket: 32 · labels: feature,auth -->
