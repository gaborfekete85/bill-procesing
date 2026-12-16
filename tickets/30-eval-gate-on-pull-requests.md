# 👷 [feature] ci: eval gate on pull requests

## Problem
A prompt or model change can lower accuracy and still be merged, because nothing checks it.

## Context
- **Where:** A GitHub Actions workflow and the eval report
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Run tests and the eval suite on pull requests that touch prompts, models or pipeline code, fail on regressions, and comment the report.

## Details
GitHub Actions runs the unit tests and the eval suite on every pull request that touches prompts, model configuration or pipeline code. The check fails if critical-field accuracy drops by more than 0.5 percentage points, any regression case breaks, or cost per document rises beyond a set margin. The report is posted as a comment on the pull request.

## Concept
Evals as CI: prompt and model changes get the same gate as code changes.

## Acceptance Criteria
- [ ] The workflow triggers on changes to the relevant paths
- [ ] Thresholds are configurable
- [ ] A comment on the pull request shows the deltas against the baseline
- [ ] Demo: a deliberately bad prompt change is blocked

## Risk
🟢 **Low** · CI only; g-stack always asks a person to merge CI changes.

## Blocked by
- #19 — builds on: Score the pipeline against a golden set

## How to test and validate

**Automated**
- The workflow itself is the test: it runs on a test pull request

**Manual check**
1. Open a pull request with a harmless change: the check passes and posts a report comment
2. Open a pull request that degrades the prompt: the check fails and the comment shows the drop
3. Change a threshold in configuration and confirm the next run uses it

<!-- billflow-ticket: 30 · labels: feature -->
