# ✨ [feature] alerting: dashboards and SLO burn-rate alerts

## Problem
Problems are noticed only when someone happens to look; nothing alerts and there is no shared view of health, quality and cost.

## Context
- **Where:** Grafana dashboards and alert rules provisioned from the repo
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Provision operations, quality and cost dashboards plus SLO burn-rate and symptom alerts that notify by email or Telegram.

## Details
Three Grafana dashboards (operations, quality, cost) are provisioned from the repo, along with alert rules: multi-window burn rate on the success-rate SLO, dead-letter queue not empty for 30 minutes, any auth failure, cost per bill above twice its baseline, and review queue older than 24 hours. Alerts reach Gabor by email or Telegram.

## Concept
SLOs and error budgets, symptom-based alerting, and multi-window burn-rate alerts.

## Acceptance Criteria
- [ ] Dashboards and alert rules live in the repo and load automatically
- [ ] An SLO file defines the targets, including success rate and p95 latency
- [ ] Every alert has a short runbook
- [ ] A deliberately triggered failure fires the matching alert end to end
- [ ] Any failed bill can be explained from the dashboards in under two minutes

## Risk
🟢 **Low** · Observability configuration only.

## Blocked by
- #17 — builds on: Metrics: success rate and agent error rate

## How to test and validate

**Automated**
- Grafana starts with every dashboard and alert rule loaded and no provisioning errors
- Alert rules are unit-tested with recorded series where the tooling supports it (for Prometheus rules, `promtool test rules`)

**Manual check**
1. Open each dashboard and confirm every panel shows data
2. Push a job into the dead-letter queue and temporarily lower the alert's wait time: the alert reaches you by Telegram or email
3. Time yourself: pick a failed bill and find out why from the dashboards alone, in under two minutes

<!-- billflow-ticket: 18 · labels: feature -->
