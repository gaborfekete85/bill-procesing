# 10: The same bill never appears twice (business deduplication)

**What to build:** A payment reminder that re-attaches the same PDF, or a vendor who re-sends a bill as a new PDF, is linked to the existing bill instead of creating a second one. Matching uses the attachment's content hash first, then a business key (creditor IBAN, invoice number, amount). The review page shows linked messages under their bill.

**Concept:** Two levels of duplicates. Ticket 09 handles technical duplicates (the same message twice); this ticket handles business duplicates (the same bill in different messages). Each needs its own key.

**Blocked by:** 03 (Read money fields from Swiss QR codes), 04 (Classify messages and close non-bills), 09 (The same email never creates two bills (idempotency))

**Status:** ready-for-agent

- [ ] Attachments are stored under their SHA-256 hash, and an identical attachment links to the existing bill
- [ ] A business-key match links a re-sent bill to the existing one
- [ ] Messages classified as payment reminders link to their original bill when one exists
- [ ] Linked messages are visible on the bill in the review page
- [ ] Tests cover the same-PDF, re-sent-PDF and reminder cases

## How to test and validate

**Automated**
- Fixtures cover the same PDF in two emails, the same bill re-rendered as a new PDF, and a reminder for an existing bill: each links to the original and never creates a second bill
- Negative test: two different bills from the same vendor with the same amount but different invoice numbers stay separate

**Manual check**
1. Forward a bill you already processed to yourself and run the poll
2. The bill count does not change, and the review page shows the forwarded message linked under the original bill
3. Repeat with a real payment reminder if you have one
