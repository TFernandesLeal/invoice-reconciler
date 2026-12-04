import sys
import json
import pandas as pd
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "YOUR_DB_PASSWORD",  # <-- Replace with your local MySQL password
    "database": "ap_reconciliation"
}

FX_RATES_TO_NZD = {
    "NZD": 1.00,
    "USD": 1.68,  # Overseas SaaS conversion rate
    "AUD": 1.10
}

def log_exception(cursor, inv, nzd_total, reason):
    sql = """
        INSERT INTO audit_exceptions 
        (invoice_number, vendor_name, po_number, billed_total, error_reason, raw_details)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    cursor.execute(sql, (
        inv.get("invoice_number"),
        inv.get("vendor_name"),
        inv.get("po_number"),
        nzd_total,
        reason,
        json.dumps(inv)
    ))
    print(f"[BLOCKED] {inv.get('invoice_number')} ({inv.get('vendor_name')}) -> Reason: {reason}")

def process_invoices(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        invoices = json.load(f)

    if isinstance(invoices, dict):
        invoices = [invoices]

    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)

    for inv in invoices:
        inv_num = inv["invoice_number"]
        vendor = inv["vendor_name"]
        po_num = inv["po_number"]
        currency = inv.get("currency", "NZD").upper()
        net = float(inv["net_amount"])
        gst = float(inv["gst_amount"])
        total = float(inv["total_amount"])

        # Guardrail 1: Currency Check & FX Conversion to NZD
        if currency not in FX_RATES_TO_NZD:
            log_exception(cursor, inv, total, f"UNSUPPORTED_CURRENCY_{currency}")
            continue

        fx_rate = FX_RATES_TO_NZD[currency]
        net_nzd = round(net * fx_rate, 2)
        gst_nzd = round(gst * fx_rate, 2)
        total_nzd = round(total * fx_rate, 2)

        # Guardrail 2: Deterministic Math Check (in original currency)
        if round(net + gst, 2) != round(total, 2):
            log_exception(cursor, inv, total_nzd, "MATH_MISMATCH")
            continue

        # Guardrail 3: Overseas Tax Rule (USD/AUD vendors cannot charge NZ GST)
        if currency != "NZD" and gst > 0:
            log_exception(cursor, inv, total_nzd, "INVALID_FOREIGN_GST")
            continue

        # Guardrail 4: Purchase Order Check (skip budget ceiling for negative Credit Notes)
        cursor.execute("SELECT approved_amount FROM purchase_orders WHERE po_number = %s", (po_num,))
        po_row = cursor.fetchone()

        if not po_row:
            log_exception(cursor, inv, total_nzd, "UNKNOWN_PO")
            continue

        if total_nzd > 0 and total_nzd > float(po_row["approved_amount"]):
            log_exception(cursor, inv, total_nzd, "PO_OVERCHARGE")
            continue

        # All checks passed -> Insert normalized NZD figures into MySQL
        try:
            insert_sql = """
                INSERT INTO invoices (invoice_number, vendor_name, po_number, net_amount, gst_amount, total_amount)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_sql, (inv_num, vendor, po_num, net_nzd, gst_nzd, total_nzd))
            doc_label = "CREDIT NOTE" if total_nzd < 0 else "APPROVED"
            print(f"[{doc_label}] {inv_num} ({vendor}) -> ${total_nzd:.2f} NZD posted ({currency} @ {fx_rate}).")
        except Error as e:
            if e.errno == 1062:
                log_exception(cursor, inv, total_nzd, "DUPLICATE_INVOICE")
            else:
                raise

    conn.commit()

    # Refresh Power BI CSV exports automatically
    pd.read_sql("SELECT * FROM vw_ap_reconciliation", conn).to_csv("bi_reconciliation.csv", index=False)
    pd.read_sql("SELECT * FROM audit_exceptions", conn).to_csv("bi_exceptions.csv", index=False)
    pd.read_sql("SELECT * FROM invoices", conn).to_csv("bi_invoices.csv", index=False)

    cursor.close()
    conn.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/process_invoice.py <path_to_extracted_json>")
        sys.exit(1)
    process_invoices(sys.argv[1])