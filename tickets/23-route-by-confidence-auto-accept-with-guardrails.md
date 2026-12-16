# 23: Route by confidence: auto-accept with guardrails

**What to build:** Bills that meet strict criteria skip review and go straight to payables: a valid QR code, or every critical field grounded, validated, above a confidence threshold and matching the vendor's known IBAN. The threshold comes from calibration data in the eval report. Above a configured amount, a second approver is required. One switch turns auto-accept off everywhere.

**Concept:** Calibration and confidence routing, the trade-off between straight-through rate and risk, the four-eyes principle, and a kill switch.

**Blocked by:** 19 (Score the pipeline against a golden set), 22 (Evidence-first review and audit log)

**Status:** ready-for-agent

- [ ] The eval report shows accuracy per confidence bucket, and the threshold is set from it
- [ ] Auto-accepted bills show which criteria they met
- [ ] Bills above the configured amount need a second approver
- [ ] The kill switch sends every bill to review immediately
- [ ] Straight-through rate is exported as a metric

## How to test and validate

**Automated**
- Routing tests over fixtures cover each combination of criteria and check auto-accept versus review
- Tests for the second-approver rule above the configured amount and for the kill switch
- The eval report includes the calibration table used to set the threshold

**Manual check**
1. Process a valid QR bill from a known vendor: it goes straight to payables and shows the criteria it met
2. Process a low-confidence bill: it goes to review
3. Process a bill above the configured amount: it needs a second approver
4. Turn on the kill switch: the next bill goes to review
5. Check the straight-through rate in Grafana
