# 03: Read money fields from Swiss QR codes

**What to build:** When a bill's PDF carries a Swiss QR code, the pipeline renders the pages, decodes the code and takes IBAN or QR-IBAN, amount, currency, creditor and payment reference from it. The LLM still fills the other fields (vendor display name, invoice number, dates). `billflow bills list` shows which fields came from the QR code. Bills without a QR code work as before.

**Concept:** Deterministic first, LLM for ambiguity. Code that parses a published standard is free, instant and always right, so model tokens are spent only on what code cannot read.

**Blocked by:** 01 (Process one bill from an email file end to end)

**Status:** ready-for-agent

- [ ] A new node decodes the Swiss QR code and parses its payload into typed fields
- [ ] For QR bills, the stored IBAN, amount, currency and reference equal the QR values
- [ ] Each stored field records its source: `qr` or `llm`
- [ ] Synthetic QR bills, generated with a QR-bill library, serve as test fixtures
- [ ] Bills without a QR code give the same result as before this ticket

## How to test and validate

**Automated**
- Synthetic QR bills generated with known values: tests assert that the decoded IBAN, amount, currency and reference equal the generated values
- Every stored field is checked for the right source label (`qr` or `llm`)
- A bill without a QR code produces the same result as before this ticket

**Manual check**
1. Process a real Swiss QR bill, such as a utility or insurance bill
2. In `billflow bills list`, confirm the money fields are marked `qr`
3. Scan the same QR code with your banking app and compare its IBAN, amount and reference with the stored values
