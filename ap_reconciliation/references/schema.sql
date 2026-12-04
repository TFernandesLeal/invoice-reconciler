CREATE DATABASE IF NOT EXISTS ap_reconciliation;
USE ap_reconciliation;

-- 1. Approved Purchase Orders (What the company agreed to pay)
CREATE TABLE IF NOT EXISTS purchase_orders (
    po_number VARCHAR(20) PRIMARY KEY,
    vendor_name VARCHAR(100) NOT NULL,
    approved_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(20) DEFAULT 'OPEN'
);

-- 2. Verified Invoices (Bills that passed Python math & PO checks)
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id INT AUTO_INCREMENT PRIMARY KEY,
    invoice_number VARCHAR(50) NOT NULL,
    vendor_name VARCHAR(100) NOT NULL,
    po_number VARCHAR(20),
    net_amount DECIMAL(10, 2) NOT NULL,
    gst_amount DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_vendor_inv (vendor_name, invoice_number)
);

-- 3. Audit Exceptions (Bills blocked by Python guardrails)
CREATE TABLE IF NOT EXISTS audit_exceptions (
    exception_id INT AUTO_INCREMENT PRIMARY KEY,
    invoice_number VARCHAR(50),
    vendor_name VARCHAR(100),
    po_number VARCHAR(20),
    billed_total DECIMAL(10, 2),
    error_reason VARCHAR(50) NOT NULL,
    raw_details TEXT,
    flagged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Power BI Reporting View (Combines POs, Invoices, and Variances)
CREATE OR REPLACE VIEW vw_ap_reconciliation AS
SELECT 
    po.po_number,
    po.vendor_name,
    po.approved_amount,
    COALESCE(inv.total_amount, 0) AS invoiced_amount,
    (COALESCE(inv.total_amount, 0) - po.approved_amount) AS variance_nzd,
    CASE 
        WHEN inv.invoice_id IS NOT NULL THEN 'APPROVED_AND_POSTED'
        WHEN ex.exception_id IS NOT NULL THEN CONCAT('BLOCKED: ', ex.error_reason)
        ELSE 'AWAITING_INVOICE'
    END AS reconciliation_status
FROM purchase_orders po
LEFT JOIN invoices inv ON po.po_number = inv.po_number
LEFT JOIN audit_exceptions ex ON po.po_number = ex.po_number;

-- Seed initial Purchase Orders for testing
INSERT IGNORE INTO purchase_orders (po_number, vendor_name, approved_amount) VALUES
('PO-101', 'Spark NZ', 115.00),
('PO-102', 'Mainfreight', 230.00),
('PO-103', 'OfficeMax', 400.00);