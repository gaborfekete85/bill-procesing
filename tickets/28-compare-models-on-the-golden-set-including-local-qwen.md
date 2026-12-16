# 28: Compare models on the golden set, including local Qwen

**What to build:** `billflow eval --compare` runs the golden set against a hosted frontier model, a cheaper hosted model and Qwen on Ollama on the home LAN machine, and produces one table: field accuracy, all-critical-correct rate, pass^k, cost per bill and p95 latency.

**Concept:** Model selection as a data question, and local models as a data-residency option.

**Blocked by:** 19 (Score the pipeline against a golden set), 27 (Versioned prompts and provenance)

**Status:** ready-for-agent

- [ ] An Ollama adapter sits behind the same extractor interface as the hosted models
- [ ] The comparison table is written as markdown and JSON
- [ ] Each model's run records the prompt version it used
- [ ] The README summarises the current recommendation with the numbers behind it

## How to test and validate

**Automated**
- Every extractor adapter, including Ollama, passes the same adapter test suite
- In CI, the comparison runs on a tiny set with stubbed adapters

**Manual check**
1. Check that Ollama on the home LAN machine is reachable
2. Run `billflow eval --compare`
3. Read the table: accuracy, pass^k, cost and latency per model
4. Sanity-check the numbers: local Qwen has no API cost, and its latency matches what you see on that machine
