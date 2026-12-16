# BillFlow tickets

Tracer-bullet tickets for BillFlow, written with Matt Pocock's `to-tickets` skill. The happy path comes first with no safeguards; every later ticket adds one production concept, so each step teaches one idea.

**How to work them:** pick any ticket whose blockers are all done (the frontier). `ready-for-agent` tickets can be handed to a coding agent; `ready-for-human` tickets need Gabor for credentials, cloud setup or labelling.

## Arc 1: Happy path

A working product with no safeguards: Gmail to extraction to human approval to CSV.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 01 | [Process one bill from an email file end to end](01-process-one-bill-from-an-email-file-end-to-end.md) | None | ready-for-agent |
| 02 | [Pick up new bills from Gmail via MCP polling](02-pick-up-new-bills-from-gmail-via-mcp-polling.md) | 01 | ready-for-human |
| 03 | [Read money fields from Swiss QR codes](03-read-money-fields-from-swiss-qr-codes.md) | 01 | ready-for-agent |
| 04 | [Classify messages and close non-bills](04-classify-messages-and-close-non-bills.md) | 01 | ready-for-agent |
| 05 | [Review and approve bills, export payables](05-review-and-approve-bills-export-payables.md) | 01 | ready-for-agent |

## Arc 2: See it

Structured logs, traces, and LLM-specific observability.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 06 | [Structured logging](06-structured-logging.md) | 01 | ready-for-agent |
| 07 | [Trace every bill with OpenTelemetry](07-trace-every-bill-with-opentelemetry.md) | 06 | ready-for-agent |
| 08 | [LLM traces in Langfuse](08-llm-traces-in-langfuse.md) | 07 | ready-for-agent |

## Arc 3: Survive failures

Idempotency, deduplication, queue, retries, dead-letter queue, circuit breakers, durable execution, chaos tests.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 09 | [The same email never creates two bills (idempotency)](09-the-same-email-never-creates-two-bills.md) | 02 | ready-for-agent |
| 10 | [The same bill never appears twice (business deduplication)](10-the-same-bill-never-appears-twice.md) | 03, 04, 09 | ready-for-agent |
| 11 | [Process bills through a durable job queue](11-process-bills-through-a-durable-job-queue.md) | 09 | ready-for-agent |
| 12 | [Classify failures and retry with backoff](12-classify-failures-and-retry-with-backoff.md) | 07, 11 | ready-for-agent |
| 13 | [Dead-letter queue and replay](13-dead-letter-queue-and-replay.md) | 12 | ready-for-agent |
| 14 | [Circuit breakers and graceful degradation](14-circuit-breakers-and-graceful-degradation.md) | 03, 12 | ready-for-agent |
| 15 | [Durable execution: resume interrupted runs and pause for review](15-durable-execution-resume-interrupted-runs-and-pause-for-review.md) | 05, 11 | ready-for-agent |
| 16 | [Chaos tests: zero lost or duplicate bills](16-chaos-tests-zero-lost-or-duplicate-bills.md) | 13, 14, 15 | ready-for-agent |

## Arc 4: Measure it

Success rate, agent error rate, dashboards and SLO alerts.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 17 | [Metrics: success rate and agent error rate](17-metrics-success-rate-and-agent-error-rate.md) | 07, 12 | ready-for-agent |
| 18 | [Dashboards and SLO alerts](18-dashboards-and-slo-alerts.md) | 17 | ready-for-agent |

## Arc 5: Prove it is right

Golden set, evals, grounding and validation.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 19 | [Score the pipeline against a golden set](19-score-the-pipeline-against-a-golden-set.md) | 03, 04 | ready-for-agent |
| 20 | [Build the real golden set](20-build-the-real-golden-set.md) | 19 | ready-for-human |
| 21 | [Reject ungrounded or invalid extractions](21-reject-ungrounded-or-invalid-extractions.md) | 17, 19 | ready-for-agent |

## Arc 6: Humans and safety

Evidence-first review, confidence routing, MCP hardening, fraud and injection defences, silent-error audits.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 22 | [Evidence-first review and audit log](22-evidence-first-review-and-audit-log.md) | 21 | ready-for-agent |
| 23 | [Route by confidence: auto-accept with guardrails](23-route-by-confidence-auto-accept-with-guardrails.md) | 19, 22 | ready-for-agent |
| 24 | [Harden the MCP connection](24-harden-the-mcp-connection.md) | 02 | ready-for-agent |
| 25 | [Stop invoice fraud and prompt injection](25-stop-invoice-fraud-and-prompt-injection.md) | 19, 23 | ready-for-agent |
| 26 | [Measure silent errors with audit sampling](26-measure-silent-errors-with-audit-sampling.md) | 18, 23 | ready-for-agent |

## Arc 7: Model operations

Versioned prompts, model comparison, fallback, CI eval gate, shadow mode.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 27 | [Versioned prompts and provenance](27-versioned-prompts-and-provenance.md) | 01 | ready-for-agent |
| 28 | [Compare models on the golden set, including local Qwen](28-compare-models-on-the-golden-set-including-local-qwen.md) | 19, 27 | ready-for-agent |
| 29 | [Model fallback chain](29-model-fallback-chain.md) | 14, 28 | ready-for-agent |
| 30 | [Eval gate on pull requests](30-eval-gate-on-pull-requests.md) | 19 | ready-for-agent |
| 31 | [Shadow-run candidate models on live traffic](31-shadow-run-candidate-models-on-live-traffic.md) | 11, 28 | ready-for-agent |

## Arc 8: Production ingestion

Gmail push with a safety net.

| # | Ticket | Blocked by | Status |
| --- | --- | --- | --- |
| 32 | [Gmail push via Pub/Sub with a history-sweep safety net](32-gmail-push-via-pub-sub-with-a-history-sweep-safety-net.md) | 11, 18 | ready-for-human |
