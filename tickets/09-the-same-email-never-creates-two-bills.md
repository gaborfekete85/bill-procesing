# 09: The same email never creates two bills (idempotency)

**What to build:** Polling twice, crashing in the middle of a poll, or receiving the same message again creates exactly one bill. The Gmail message ID is the idempotency key: a unique constraint turns a second insert into a no-op. Every step with side effects (saving a bill, exporting) is safe to repeat.

**Concept:** At-least-once delivery and idempotency. Distributed systems deliver some things twice; instead of trying to prevent duplicates, you make repeats harmless.

**Blocked by:** 02 (Pick up new bills from Gmail via MCP polling)

**Status:** ready-for-agent

- [ ] Ingested messages are recorded with a unique message ID, and re-ingesting one is a no-op
- [ ] Saving a bill is an upsert keyed on the message ID
- [ ] A test runs the same poll twice and finds exactly one bill
- [ ] A test kills the process after saving a bill but before storing the poll cursor, reruns, and finds exactly one bill
- [ ] A repeated export does not duplicate rows in the CSV

## How to test and validate

**Automated**
- Running the same poll twice produces exactly one bill
- A crash test injects a failure after the bill is saved but before the cursor is stored, reruns, and still finds one bill
- Exporting twice produces no duplicate CSV rows
- Inserting the same message ID directly into the database is rejected or ignored

**Manual check**
1. Reset the stored poll cursor and run `billflow poll` twice
2. `billflow bills list` shows no duplicates
3. In `psql`, count rows grouped by message ID: every count is 1
