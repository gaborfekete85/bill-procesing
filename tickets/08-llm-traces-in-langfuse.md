# 08: LLM traces in Langfuse

**What to build:** The Collector also forwards LLM spans to a self-hosted Langfuse, added to Docker Compose. In Langfuse, Gabor can open one bill and see each model call with its model, tokens, latency and cost, grouped under that bill.

**Concept:** LLM observability. General tracing shows timing; an LLM-focused tool shows tokens, cost and model behaviour per call, which is what you use to debug prompts.

**Blocked by:** 07 (Trace every bill with OpenTelemetry)

**Status:** ready-for-agent

- [ ] Langfuse runs locally and receives spans from the Collector over OTLP, not from a Langfuse SDK inside pipeline code
- [ ] All model calls for one bill are grouped under that bill's trace
- [ ] Cost per call is computed from token counts and a configured price table
- [ ] Turning Langfuse off is a Collector configuration change only

## How to test and validate

**Automated**
- The Collector configuration passes the Collector's own `validate` command
- A unit test checks the cost calculation from token counts and the price table

**Manual check**
1. Open Langfuse locally and process a bill
2. Find that bill's trace and check model, tokens, latency and cost for each call
3. Compare the cost roughly with the provider's usage console for the same calls
4. Remove the Langfuse exporter from the Collector config and restart it: the app behaves exactly the same
