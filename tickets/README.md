# BillFlow tickets

One ticket per file, in [g-stack](https://github.com/gaborfekete85/g-stack)'s ticket format, in build order. The happy path comes first with no safeguards; every later ticket adds one production concept.

Each file has g-stack's six required sections (Problem, Context, Fix, Acceptance Criteria, Risk, Blocked by) plus three extra ones: **Details** (the full description), **Concept** (what you learn) and **How to test and validate**. All 32 pass `g-stack ticket check`.

## Filing them on GitHub

Ticket `NN` becomes issue `#NN`, because the Blocked by lines name issue numbers. File them in order with the script, which checks the numbering and stops on any mismatch:

```bash
uv run python scripts/file_tickets.py            # dry run: checks every ticket and prints the plan
uv run python scripts/file_tickets.py --create   # creates labels and issues, puts each card in Backlog
```

Run `/gs-onboard` first so the board exists; the script then puts each new issue in the Backlog column.

## Working them with g-stack

- `/gs-lint` checks the Backlog; move the cards you want built to Ready yourself.
- `/gs-ship <N>` builds, tests and reviews one ticket. Use it one ticket at a time to learn each concept; `/gs-board run` works the whole board without you.
- The merge policy is `human`: every merge waits for your `done` comment. Tickets labelled `money` or `auth` always need you, whatever the policy.
- Tickets marked **Needs you** have a step only you can do (sign-in, cloud setup, labelling real bills). Keep them out of Ready until that step is done.

## Arc 1: Happy path

A working product with no safeguards: Gmail to extraction to human approval to CSV.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #1 | [✨ [feature] pipeline: process one bill from an email file end to end](01-process-one-bill-from-an-email-file-end-to-end.md) | None | feature |  |
| #2 | [✨ [feature] ingest: pick up new bills from Gmail via MCP polling](02-pick-up-new-bills-from-gmail-via-mcp-polling.md) | #1 | feature, auth | yes |
| #3 | [✨ [feature] extract: read money fields from Swiss QR codes](03-read-money-fields-from-swiss-qr-codes.md) | #1 | feature, money |  |
| #4 | [✨ [feature] classify: label messages and close non-bills](04-classify-messages-and-close-non-bills.md) | #1 | feature |  |
| #5 | [✨ [feature] review: approve bills and export payables to CSV](05-review-and-approve-bills-export-payables.md) | #1 | feature, money |  |

## Arc 2: See it

Structured logs, traces, and LLM-specific observability.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #6 | [✨ [feature] logging: structured JSON log events with redaction](06-structured-logging.md) | #1 | feature |  |
| #7 | [✨ [feature] tracing: one OpenTelemetry trace per bill](07-trace-every-bill-with-opentelemetry.md) | #6 | feature |  |
| #8 | [✨ [feature] tracing: LLM traces and cost in Langfuse](08-llm-traces-in-langfuse.md) | #7 | feature |  |

## Arc 3: Survive failures

Idempotency, deduplication, queue, retries, dead-letter queue, circuit breakers, durable execution, chaos tests.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #9 | [✨ [feature] ingest: the same email never creates two bills](09-the-same-email-never-creates-two-bills.md) | #2 | feature |  |
| #10 | [✨ [feature] dedupe: link reminders and re-sent bills to the original](10-the-same-bill-never-appears-twice.md) | #3, #4, #9 | feature |  |
| #11 | [✨ [feature] queue: process bills through a durable job queue](11-process-bills-through-a-durable-job-queue.md) | #9 | feature |  |
| #12 | [✨ [feature] resilience: classify failures and retry with backoff](12-classify-failures-and-retry-with-backoff.md) | #7, #11 | feature |  |
| #13 | [✨ [feature] resilience: dead-letter queue and replay](13-dead-letter-queue-and-replay.md) | #12 | feature |  |
| #14 | [✨ [feature] resilience: circuit breakers and graceful degradation](14-circuit-breakers-and-graceful-degradation.md) | #3, #12 | feature |  |
| #15 | [✨ [feature] workflow: durable execution and review pauses](15-durable-execution-resume-interrupted-runs-and-pause-for-review.md) | #5, #11 | feature |  |
| #16 | [🧪 [tests] chaos: zero lost or duplicate bills under failure](16-chaos-tests-zero-lost-or-duplicate-bills.md) | #13, #14, #15 | feature |  |

## Arc 4: Measure it

Success rate, agent error rate, dashboards and SLO alerts.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #17 | [✨ [feature] metrics: success rate and agent error rate](17-metrics-success-rate-and-agent-error-rate.md) | #7, #12 | feature |  |
| #18 | [✨ [feature] alerting: dashboards and SLO burn-rate alerts](18-dashboards-and-slo-alerts.md) | #17 | feature |  |

## Arc 5: Prove it is right

Golden set, evals, grounding and validation.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #19 | [✨ [feature] evals: score the pipeline against a golden set](19-score-the-pipeline-against-a-golden-set.md) | #3, #4 | feature |  |
| #20 | [🧪 [tests] evals: build the real golden set from 50 bills](20-build-the-real-golden-set.md) | #19 | feature | yes |
| #21 | [✨ [feature] extract: reject ungrounded or invalid extractions](21-reject-ungrounded-or-invalid-extractions.md) | #17, #19 | feature, money |  |

## Arc 6: Humans and safety

Evidence-first review, confidence routing, MCP hardening, fraud and injection defences, silent-error audits.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #22 | [✨ [feature] review: evidence-first review page and audit log](22-evidence-first-review-and-audit-log.md) | #21 | feature, money |  |
| #23 | [✨ [feature] routing: auto-accept confident bills with guardrails](23-route-by-confidence-auto-accept-with-guardrails.md) | #19, #22 | feature, money |  |
| #24 | [🔒 [feature] mcp: read-only tool allowlist and schema contract](24-harden-the-mcp-connection.md) | #2 | feature |  |
| #25 | [🔒 [feature] safety: stop invoice fraud and prompt injection](25-stop-invoice-fraud-and-prompt-injection.md) | #19, #23 | feature, money |  |
| #26 | [✨ [feature] quality: measure silent errors with audit sampling](26-measure-silent-errors-with-audit-sampling.md) | #18, #23 | feature |  |

## Arc 7: Model operations

Versioned prompts, model comparison, fallback, CI eval gate, shadow mode.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #27 | [✨ [feature] models: versioned prompts and provenance](27-versioned-prompts-and-provenance.md) | #1 | feature |  |
| #28 | [✨ [feature] evals: compare models on the golden set, incl. local Qwen](28-compare-models-on-the-golden-set-including-local-qwen.md) | #19, #27 | feature |  |
| #29 | [✨ [feature] models: fallback chain across model providers](29-model-fallback-chain.md) | #14, #28 | feature |  |
| #30 | [👷 [feature] ci: eval gate on pull requests](30-eval-gate-on-pull-requests.md) | #19 | feature |  |
| #31 | [✨ [feature] models: shadow-run candidate models on live traffic](31-shadow-run-candidate-models-on-live-traffic.md) | #11, #28 | feature |  |

## Arc 8: Production ingestion

Gmail push with a safety net.

| Issue | Ticket | Blocked by | Labels | Needs you |
| --- | --- | --- | --- | --- |
| #32 | [✨ [feature] ingest: Gmail push via Pub/Sub with a sweep safety net](32-gmail-push-via-pub-sub-with-a-history-sweep-safety-net.md) | #11, #18 | feature, auth | yes |
