# ✨ [feature] models: versioned prompts and provenance

## Problem
Prompt text and model choices live in code, so it is unclear which version produced a stored value or a metric.

## Context
- **Where:** A prompts folder, model configuration, bills, spans and eval results
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Move prompts into versioned files, pin model settings per step in one config file, and record model and prompt version on every output.

## Details
Prompts live in versioned files, and one configuration file pins provider, model, temperature, max tokens and prompt version for each step. Every stored bill, span and eval result records the model and prompt version, so any metric can be sliced by what changed.

## Concept
Treat prompts and models as versioned configuration, and record provenance on every output.

## Acceptance Criteria
- [ ] Prompts are stored as versioned files, with no prompt strings in code
- [ ] One configuration file selects the model and prompt version per step
- [ ] Model and prompt version are recorded on bills, spans and eval results
- [ ] Changing the prompt version is a configuration change that shows up in metrics

## Risk
🟢 **Low** · Refactor plus provenance fields.

## Blocked by
- #1 — builds on: Process one bill from an email file end to end

## How to test and validate

**Automated**
- A test loads every prompt version referenced in the configuration and fails if a file is missing
- Tests assert that bills, spans and eval results carry the model and prompt version

**Manual check**
1. Change the prompt version in configuration and process a bill
2. The bill record, its trace and the metric labels all show the new version
3. In Grafana, split a metric by prompt version

<!-- billflow-ticket: 27 · labels: feature -->
