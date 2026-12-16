# 18: Dashboards and SLO alerts

**What to build:** Three Grafana dashboards (operations, quality, cost) are provisioned from the repo, along with alert rules: multi-window burn rate on the success-rate SLO, dead-letter queue not empty for 30 minutes, any auth failure, cost per bill above twice its baseline, and review queue older than 24 hours. Alerts reach Gabor by email or Telegram.

**Concept:** SLOs and error budgets, symptom-based alerting, and multi-window burn-rate alerts.

**Blocked by:** 17 (Metrics: success rate and agent error rate)

**Status:** ready-for-agent

- [ ] Dashboards and alert rules live in the repo and load automatically
- [ ] An SLO file defines the targets, including success rate and p95 latency
- [ ] Every alert has a short runbook
- [ ] A deliberately triggered failure fires the matching alert end to end
- [ ] Any failed bill can be explained from the dashboards in under two minutes

## How to test and validate

**Automated**
- Grafana starts with every dashboard and alert rule loaded and no provisioning errors
- Alert rules are unit-tested with recorded series where the tooling supports it (for Prometheus rules, `promtool test rules`)

**Manual check**
1. Open each dashboard and confirm every panel shows data
2. Push a job into the dead-letter queue and temporarily lower the alert's wait time: the alert reaches you by Telegram or email
3. Time yourself: pick a failed bill and find out why from the dashboards alone, in under two minutes
