# ✨ [feature] models: fallback chain across model providers

## Problem
When the primary model provider is down, bills that need the LLM wait until it returns.

## Context
- **Where:** The extractor, circuit breakers, configuration
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Fall back to the next model in a configured chain on availability errors only, and record every fallback.

## Details
When the primary model's breaker is open, or a transient failure exhausts its retries, extraction falls back to the next model in a configured chain. Every fallback is recorded and counted, and only models that pass the eval gate may be in the chain.

## Concept
Graceful degradation across providers. Fallback is for availability; it must never be used to hide quality failures.

## Acceptance Criteria
- [ ] The fallback chain is configurable
- [ ] Fallback triggers only on availability error classes, never on validation failures
- [ ] A `fallback_used` marker is recorded on the bill, the span and a metric
- [ ] A test stubs the primary model as down and sees the bill complete on the secondary

## Risk
🟡 **Medium** · Must never be used to hide quality failures.

## Blocked by
- #14 — builds on: Circuit breakers and graceful degradation
- #28 — builds on: Compare models on the golden set, including local Qwen

## How to test and validate

**Automated**
- With the primary breaker open, the secondary model is used and `fallback_used` is recorded
- A validation failure does not trigger a fallback
- Configuration validation refuses a model in the chain that has not passed the eval gate

**Manual check**
1. Point the primary model at an unreachable address and process a bill: it completes on the fallback
2. Check that the bill, its trace and the metric all show `fallback_used`
3. Restore the primary: the next bill uses it again

<!-- billflow-ticket: 29 · labels: feature -->
