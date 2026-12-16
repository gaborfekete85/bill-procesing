# 31: Shadow-run candidate models on live traffic

**What to build:** A candidate model processes a share of live bills in parallel with production. Its output is stored but never used. A disagreement report lists the fields where the candidate and production differ, for manual review before promoting the candidate.

**Concept:** Shadow mode and canary releases before promoting a model.

**Blocked by:** 11 (Process bills through a durable job queue), 28 (Compare models on the golden set, including local Qwen)

**Status:** ready-for-agent

- [ ] The shadow share is configurable
- [ ] Shadow results never affect bills or payables
- [ ] A disagreement report is produced per field
- [ ] Shadow cost is tracked separately from production cost

## How to test and validate

**Automated**
- Shadow output is never written to bills or payables
- The disagreement report is generated correctly from fixtures

**Manual check**
1. Set the shadow share to 100% with a candidate model and process several bills
2. Production results are unchanged, and shadow results are stored separately
3. Read the disagreement report and check a few differences by hand
4. Shadow cost shows separately on the cost dashboard
