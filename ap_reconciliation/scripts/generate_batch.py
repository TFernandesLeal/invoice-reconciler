import os
import random
import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "YOUR_MYSQL_PASSWORD",  # <-- Replace with your local MySQL password
    "database": "ap_reconciliation"
}

VENDORS = [
    ("Spark NZ", "Fibre & Mobile Fleet Plan"),
    ("Datacom NZ", "Azure Cloud Hosting & Support"),
    ("Mainfreight", "North Island Linehaul Freight"),
    ("OfficeMax", "Ergonomic Chairs & Stationery"),
    ("PB Tech", "Laptops & USB-C Docks"),
    ("Air New Zealand", "AKL-WLG Corporate Flights"),
    ("Xero NZ", "Accounting Platform Subscription"),
    ("Noel Leeming Commercial", "Meeting Room AV Hardware"),
    ("NZ Post Business", "Overnight Courier Satchels"),
    ("Genesis Energy", "Auckland Office Electricity"),
    ("Watercare Commercial", "Commercial Water & Wastewater"),
    ("Fletcher Building Supplies", "Warehouse Maintenance Materials")
]

def generate_50_observations():
    random.seed(42)  # Reproducible dataset for portfolio consistency
    os.makedirs("assets/sample_invoices", exist_ok=True)

    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    for i in range(1, 51):
        po_num = f"PO-{200 + i}"
        inv_num = f"INV-2026-{300 + i}"
        vendor, desc = random.choice(VENDORS)

        # Base approved net and total (with 15% NZ GST)
        approved_net = round(random.uniform(120.0, 2400.0), 2)
        approved_gst = round(approved_net * 0.15, 2)
        approved_total = round(approved_net + approved_gst, 2)

        # Distribute scenarios: ~70% Valid, ~15% PO Overcharge, ~10% Math Error, ~5% Unknown PO
        roll = random.random()
        if roll < 0.70:
            # Valid invoice matching PO
            net, gst, total = approved_net, approved_gst, approved_total
            po_to_insert = po_num
            inv_po_ref = po_num
        elif roll < 0.85:
            # PO Overcharge (valid math, exceeds PO budget by 10%–35%)
            net = round(approved_net * random.uniform(1.10, 1.35), 2)
            gst = round(net * 0.15, 2)
            total = round(net + gst, 2)
            po_to_insert = po_num
            inv_po_ref = po_num
        elif roll < 0.95:
            # Math Mismatch (invoice total padded by $15–$85)
            net, gst = approved_net, approved_gst
            total = round(approved_total + random.uniform(15.0, 85.0), 2)
            po_to_insert = po_num
            inv_po_ref = po_num
        else:
            # Unknown PO (no matching PO in MySQL)
            net, gst, total = approved_net, approved_gst, approved_total
            po_to_insert = None
            inv_po_ref = f"PO-99{i}"

        if po_to_insert:
            cursor.execute(
                "INSERT IGNORE INTO purchase_orders (po_number, vendor_name, approved_amount) VALUES (%s, %s, %s)",
                (po_to_insert, vendor, approved_total)
            )

        invoice_text = (
            f"TAX INVOICE\n"
            f"Vendor: {vendor}\n"
            f"Invoice Number: {inv_num}\n"
            f"PO Reference: {inv_po_ref}\n"
            f"Date: 2026-12-03\n"
            f"Description: {desc}\n"
            f"Net Amount: {net:.2f}\n"
            f"GST (15%): {gst:.2f}\n"
            f"Total NZD: {total:.2f}\n"
        )

        file_path = os.path.join("assets", "sample_invoices", f"inv_{200 + i}.txt")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(invoice_text)

    conn.commit()
    cursor.close()
    conn.close()
    print("Generated 50 Purchase Orders in MySQL and 50 invoice files in assets/sample_invoices/.")

if __name__ == "__main__":
    generate_50_observations()