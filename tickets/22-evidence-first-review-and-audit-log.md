# ✨ [feature] review: evidence-first review page and audit log

## Problem
Reviewers have to re-read the whole PDF to check each field, and their corrections are lost instead of improving the system.

## Context
- **Where:** The review page, a corrections table, an append-only audit log
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Show each field beside its highlighted evidence, store corrections as structured records, and write every state change to an append-only audit log.

## Details
On the review page, each field is shown beside the highlighted text in the source document it came from, and the reason the bill needs review is shown first. Every edit is stored as a structured correction (field, old value, new value, reviewer, time), and every state change is written to an append-only audit log.

## Concept
Human-in-the-loop design that makes reviewers fast and accurate, corrections that double as labels, and an audit trail.

## Acceptance Criteria
- [ ] Each field's evidence is highlighted in the source on the review page
- [ ] The review reason appears at the top of each bill
- [ ] Corrections are stored as structured records and can be exported in the golden set format
- [ ] The audit log is append-only: the application cannot update or delete its rows
- [ ] Corrections per field are exported as a metric

## Risk
🟡 **Medium** · The audit log must stay append-only.

## Blocked by
- #21 — builds on: Reject ungrounded or invalid extractions

## How to test and validate

**Automated**
- Corrections are stored as structured records, and their export validates against the golden-set schema
- A database test proves the application's role cannot update or delete audit log rows

**Manual check**
1. Open a bill in review: each field highlights its source text
2. Correct a field, then check the correction record and the audit log entry
3. Try to delete an audit row as the application's database user: it is refused
4. Export the corrections and validate them as golden-set files

<!-- billflow-ticket: 22 · labels: feature,money -->
