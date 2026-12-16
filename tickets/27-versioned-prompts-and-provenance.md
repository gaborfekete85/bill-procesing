# 27: Versioned prompts and provenance

**What to build:** Prompts live in versioned files, and one configuration file pins provider, model, temperature, max tokens and prompt version for each step. Every stored bill, span and eval result records the model and prompt version, so any metric can be sliced by what changed.

**Concept:** Treat prompts and models as versioned configuration, and record provenance on every output.

**Blocked by:** 01 (Process one bill from an email file end to end)

**Status:** ready-for-agent

- [ ] Prompts are stored as versioned files, with no prompt strings in code
- [ ] One configuration file selects the model and prompt version per step
- [ ] Model and prompt version are recorded on bills, spans and eval results
- [ ] Changing the prompt version is a configuration change that shows up in metrics

## How to test and validate

**Automated**
- A test loads every prompt version referenced in the configuration and fails if a file is missing
- Tests assert that bills, spans and eval results carry the model and prompt version

**Manual check**
1. Change the prompt version in configuration and process a bill
2. The bill record, its trace and the metric labels all show the new version
3. In Grafana, split a metric by prompt version
