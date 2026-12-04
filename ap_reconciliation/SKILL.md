---
name: invoice-reconciler
description: Extracts structured data from supplier invoices (NZD/USD/AUD and Credit Notes), validates tax rules, FX conversion, and Purchase Order limits via scripts/process_invoice.py, and refreshes Power BI exports. Use whenever asked to process, audit, or reconcile supplier invoices.
---

# Supplier Invoice Reconciler Skill

## Workflow Steps
1. **Inspect Schema:** Read `references/schema.sql` to confirm exact column names and types.
2. **Extract Data:** Read target invoice files inside `assets/sample_invoices/`. Extract each invoice into a JSON array saved as `temp_extracted.json` with these exact keys:
   - `invoice_number` (string)
   - `vendor_name` (string)
   - `po_number` (string)
   - `currency` (string: `"NZD"`, `"USD"`, or `"AUD"` — default to `"NZD"` if unspecified)
   - `net_amount` (float — negative if Credit Note)
   - `gst_amount` (float — `0.0` for overseas zero-rated SaaS invoices; negative if Credit Note)
   - `total_amount` (float — negative if Credit Note)
3. **Run Deterministic Gatekeeper:** Execute `python scripts/process_invoice.py temp_extracted.json` in the terminal.
4. **Clean Up & Report:** Delete `temp_extracted.json` after execution and present a summary table showing `[APPROVED]`, `[CREDIT NOTE]`, and `[BLOCKED]` results.

## Known Pitfalls & Rules
- **Overseas SaaS Vendors (0% GST):** Foreign bills (e.g., AWS, OpenAI, Anthropic in USD) do not charge 15% NZ GST. Extract `gst_amount: 0.0` and `currency: "USD"`; let Python handle FX conversion to NZD.
- **Credit Notes:** Preserve negative signs (`-`) on `net_amount`, `gst_amount`, and `total_amount` when a document is labeled `CREDIT NOTE` or `REFUND`.
- **Never Fix Vendor Math:** Extract exact printed figures even if `net_amount + gst_amount != total_amount`.