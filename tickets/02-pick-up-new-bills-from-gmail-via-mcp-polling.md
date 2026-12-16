# ✨ [feature] ingest: pick up new bills from Gmail via MCP polling

## Problem
Bills are only processed when someone saves an email file by hand; new bills arriving in Gmail are ignored.

## Context
- **Where:** New `billflow poll` command, a mail-source interface, an MCP client talking to a Gmail MCP server
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)
- **Needs a person:** Gabor signs in to Gmail and authorises the MCP server. Keep this card out of Ready until that is done.

## Fix
Add an MCP mail source that searches Gmail for bill messages since the last poll and feeds each one into the existing pipeline.

## Details
`billflow poll` connects to a Gmail MCP server, searches for messages that match the bill query and arrived since the last poll, downloads each message and its attachments, and runs it through the same pipeline as ticket 01. Running the poll on a timer makes new bills appear in `billflow bills list` with no manual steps.

Happy path: it assumes the MCP server is up and every message processes cleanly. Needs Gabor to sign in to Gmail and authorise the MCP server; the rest can be built by an agent.

## Concept
MCP as the integration layer. The app is an MCP client that calls a server's tools (search, get message, download attachment) instead of calling the Gmail API itself, which makes the mail source swappable.

## Acceptance Criteria
- [ ] Gabor has authorised an MCP server against his Gmail account
- [ ] The bill query and the poll interval are configuration, not code
- [ ] A test email with a PDF bill sent to the mailbox appears in `billflow bills list` after the next poll
- [ ] The time of the last poll is stored, so the next poll asks only for newer messages
- [ ] Mail sources sit behind one interface, so the file source from ticket 01 and the MCP source are interchangeable in tests

## Risk
🟡 **Medium** · Reads a real mailbox and needs an OAuth sign-in; only read tools are used.

## Blocked by
- #1 — builds on: Process one bill from an email file end to end

## How to test and validate

**Automated**
- Tests run the poll against a fake mail source that returns fixture messages, and check that new messages are processed and the stored last-poll time moves forward
- One test runs the same pipeline with the file source and with the MCP source behind the shared interface

**Manual check**
1. Send yourself an email with a PDF bill that matches the bill query
2. Run `billflow poll` once, or wait for the timer
3. `billflow bills list` shows the new bill, and running `billflow poll` again finds no new messages
4. Send an email that does not match the query and confirm it is not picked up

<!-- billflow-ticket: 02 · labels: feature,auth -->
