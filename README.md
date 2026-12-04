# AP Invoice Reconciler: Bounded-Autonomy AI Workflow (Agent Skills + Python + MySQL + Power BI)

A hybrid **probabilistic-deterministic** Accounts Payable (AP) reconciliation engine designed to eliminate enterprise AI rollbacks and financial leakage. 

Rather than allowing a Large Language Model (LLM) to mutate financial ledgers directly, this architecture pairs **modular Agent Skills (`SKILL.md`)** for semantic document parsing with **deterministic Python validation rules**, an **ACID-compliant MySQL schema (`ap_reconciliation`)**, and **Power BI executive telemetry**.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    INV["<b>Incoming Invoice</b><br/><i>Multi-Currency PDF / JSON</i>"] --> SKILL["<b>Agent Skill Layer (SKILL.md)</b><br/><i>Contextual Routing & Semantic Extraction</i>"]
    SKILL --> PY["<b>Deterministic Python Engine</b><br/><i>scripts/process_invoice.py</i>"]
    PY --> DB[("<b>MySQL: ap_reconciliation</b><br/><i>purchase_orders · invoices · audit_exceptions</i>")]
    DB --> BI["<b>Power BI Telemetry</b><br/><i>STP Rate · Variance Yield · Exception Queue</i>"]

    style SKILL fill:#e0f2fe,stroke:#0284c7,color:#0f172a
    style PY fill:#fef3c7,stroke:#d97706,color:#0f172a
    style DB fill:#dcfce7,stroke:#16a34a,color:#0f172a
    style BI fill:#f3e8ff,stroke:#9333ea,color:#0f172a
