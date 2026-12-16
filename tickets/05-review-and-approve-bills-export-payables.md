# ✨ [feature] review: approve bills and export payables to CSV

## Problem
Extracted bills cannot be checked, corrected or turned into payments; there is no step where a person approves them.

## Context
- **Where:** A small review web page, a payables list, a new `billflow export` command
- **Who:** Gabor, who receives the bills and approves payments
- **Design doc:** `docs/` (BillFlow architecture and best practices)

## Fix
Add a review page to edit, approve or reject bills, and an export command that writes approved bills to CSV.

## Details
A small web page lists extracted bills with their fields. Gabor can edit a field, then approve or reject the bill. Approved bills appear in a payables list, and `billflow export` writes them to a CSV file. For now every bill goes through this page; nothing is approved automatically.

This completes the happy path: an email arrives in Gmail, the bill appears on the page, Gabor approves it, and the CSV contains it.

## Concept
Human in the loop. The system proposes and a person decides; nothing that moves money happens on its own.

## Acceptance Criteria
- [ ] The review page lists bills awaiting review with all extracted fields
- [ ] Editing a field and approving stores the corrected values
- [ ] A rejected bill never reaches the payables list
- [ ] `billflow export` writes approved, not yet exported bills to CSV and marks them as exported
- [ ] One end-to-end test covers process, approve and export

## Risk
🟡 **Medium** · First UI, and the path that leads to payments.

## Blocked by
- #1 — builds on: Process one bill from an email file end to end

## How to test and validate

**Automated**
- API tests for listing, editing, approving and rejecting a bill
- End-to-end test: process a fixture, approve it with an edited field, export, and find the corrected values in the CSV
- A rejected bill never appears in an export

**Manual check**
1. Start the web page and open it in the browser
2. Edit one field on a bill and approve it; reject another bill
3. Run `billflow export` and open the CSV in Numbers or Excel: the approved bill with your edit is there, the rejected one is not
4. Full happy-path demo: send yourself a bill email, wait for the poll, approve it on the page, export

<!-- billflow-ticket: 05 · labels: feature,money -->
