"""
Generate an illustrative dataset for the landed-cost allocation demo.

All figures are synthetic. Product names, costs, duty rates and tariff rates are
illustrative only: they are not any company's real data and not customs advice.

Usage:
    python data_gen/generate_data.py            # writes CSVs to landed_cost_dbt/seeds/
    python data_gen/generate_data.py --out DIR  # writes CSVs somewhere else
"""
import argparse
import csv
import random
from pathlib import Path

SEED = 42

# Additional tariff layer applied on top of the base duty rate (illustrative).
ADDITIONAL_TARIFF_RATE = 0.30
# Merchandise processing fee + harbor maintenance fee, as a share of entered value (simplified).
CUSTOMS_FEE_RATE = 0.003464 + 0.00125
# Tariff assumption used when the standard costs were set earlier in the year.
STD_TARIFF_ASSUMPTION = 0.20
STD_FREIGHT_AND_OTHER = 0.06

PRODUCTS = [
    # sku, name, category, hts_code, base_duty_rate, unit_weight_kg, unit_volume_cbm, supplier, unit_cost
    ("PHR-CLS",  "Pet hair remover, classic",        "Hair removal", "3924.90.56", 0.034, 0.12, 0.0009, "SUP-01", 1.85),
    ("PHR-PRO",  "Pet hair remover, pro",            "Hair removal", "3924.90.56", 0.034, 0.16, 0.0012, "SUP-01", 2.40),
    ("PHR-XTR",  "Pet hair remover, extra-wide",     "Hair removal", "3924.90.56", 0.034, 0.28, 0.0021, "SUP-01", 3.30),
    ("PHR-MIN2", "Mini hair remover, 2-pack",        "Hair removal", "3924.90.56", 0.034, 0.10, 0.0007, "SUP-01", 1.60),
    ("GLV-PR",   "Grooming glove, pair",             "Grooming",     "4015.19.50", 0.030, 0.15, 0.0010, "SUP-02", 1.10),
    ("KIT-7",    "7-in-1 grooming kit",              "Grooming",     "8510.20.00", 0.040, 1.40, 0.0180, "SUP-02", 14.50),
    ("TAB-30",   "Washer cleaning tablets, 30 ct",   "Consumables",  "3402.90.50", 0.040, 0.45, 0.0011, "SUP-03", 2.20),
]

SUPPLIERS = {
    "SUP-01": ("Supplier A", "Ningbo", "FOB Ningbo"),
    "SUP-02": ("Supplier B", "Shenzhen", "FOB Shenzhen"),
    "SUP-03": ("Supplier C", "Guangzhou", "FOB Guangzhou"),
}

# po_number, supplier, [(sku, qty)], po_date
PURCHASE_ORDERS = [
    ("PO-24101", "SUP-01", [("PHR-CLS", 20000), ("PHR-PRO", 15000), ("PHR-XTR", 6000), ("PHR-MIN2", 10000)], "2026-09-08"),
    ("PO-24102", "SUP-02", [("GLV-PR", 12000), ("KIT-7", 2500)], "2026-09-15"),
    ("PO-24103", "SUP-03", [("TAB-30", 18000)], "2026-09-22"),
]

# shipment_id, po_number, container, ship_date, arrival_date, freight vendor, broker, broker_fee, insurance
SHIPMENTS = [
    ("SHP-01", "PO-24101", "40HC", "2026-10-02", "2026-10-24", "Ocean Carrier X", "Broker Y", 450.00, 310.00),
    ("SHP-02", "PO-24102", "40HC", "2026-10-09", "2026-10-31", "Ocean Carrier X", "Broker Y", 425.00, 420.00),
    ("SHP-03", "PO-24103", "LCL",  "2026-10-16", "2026-11-06", "Ocean Carrier Z", "Broker Y", 380.00, 140.00),
]

# Freight invoice charge lines. Detention is an abnormal cost, expensed rather than capitalized.
FREIGHT_CHARGES = [
    ("SHP-01", "Ocean freight",  6400.00, "Y", ""),
    ("SHP-01", "Drayage",         950.00, "Y", ""),
    ("SHP-01", "Fuel surcharge",  450.00, "Y", ""),
    ("SHP-02", "Ocean freight",  6100.00, "Y", ""),
    ("SHP-02", "Drayage",         900.00, "Y", ""),
    ("SHP-02", "Fuel surcharge",  400.00, "Y", ""),
    ("SHP-03", "Ocean freight",  3100.00, "Y", ""),
    ("SHP-03", "Drayage",         650.00, "Y", ""),
    ("SHP-03", "Fuel surcharge",  150.00, "Y", ""),
    ("SHP-03", "Detention",       275.00, "N", "Late container pickup; abnormal cost, expensed"),
]

# Units actually received by the 3PL where they differ from units shipped.
RECEIPT_DIFFERENCES = {("SHP-01", "PHR-PRO"): -120, ("SHP-02", "KIT-7"): -12}

# Channel pricing: sku -> {channel: unit price}. Wholesale channels sell at wholesale prices.
PRICES = {
    "PHR-CLS":  {"DTC": 12.99, "Walmart": 6.25,  "Target": 6.50,  "UK": 6.80},
    "PHR-PRO":  {"DTC": 16.99, "Walmart": 8.50,  "Target": 8.75,  "UK": 9.10},
    "PHR-XTR":  {"DTC": 24.99, "Walmart": 12.25, "Target": 12.75, "UK": 13.20},
    "PHR-MIN2": {"DTC": 14.99, "Walmart": 7.25,  "Target": 7.50,  "UK": 7.90},
    "GLV-PR":   {"DTC": 12.99, "Walmart": 6.25,  "Target": 6.40,  "UK": 6.70},
    "KIT-7":    {"DTC": 119.00, "Target": 58.00, "UK": 61.00},
    "TAB-30":   {"DTC": 19.99, "Walmart": 9.50,  "Target": 9.80,  "UK": 10.40},
}
# fee_rate: payment/marketplace fees and promotions; allowance_rate: retailer deductions and allowances
CHANNEL_TERMS = {
    "DTC":     {"fee_rate": 0.129, "allowance_rate": 0.000, "fulfillment": 3.20},
    "Walmart": {"fee_rate": 0.000, "allowance_rate": 0.060, "fulfillment": 0.35},
    "Target":  {"fee_rate": 0.000, "allowance_rate": 0.050, "fulfillment": 0.40},
    "UK":      {"fee_rate": 0.000, "allowance_rate": 0.040, "fulfillment": 0.90},
}
KIT_DTC_FULFILLMENT = 9.50
UNIT_RANGES = {"DTC": (900, 2600), "Walmart": (1500, 4200), "Target": (700, 2000), "UK": (300, 900)}


def r2(x):
    return round(x + 1e-9, 2)


def write(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  wrote {path.name:28s} {len(rows):4d} rows")


def main(out_dir: Path):
    random.seed(SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    prod = {p[0]: p for p in PRODUCTS}

    # products
    rows = []
    for sku, name, cat, hts, base, wt, vol, sup, cost in PRODUCTS:
        std = r2(cost * (1 + base + STD_TARIFF_ASSUMPTION + STD_FREIGHT_AND_OTHER))
        rows.append([sku, name, cat, hts, base, wt, vol, sup, std])
    write(out_dir / "products.csv",
          ["sku", "product_name", "category", "hts_code", "base_duty_rate", "unit_weight_kg",
           "unit_volume_cbm", "supplier_id", "std_landed_unit_cost"], rows)

    # suppliers
    write(out_dir / "suppliers.csv", ["supplier_id", "supplier_name", "city", "incoterm"],
          [[k, *v] for k, v in SUPPLIERS.items()])

    # purchase order lines
    po_rows, po_lines = [], {}
    for po, sup, lines, po_date in PURCHASE_ORDERS:
        for i, (sku, qty) in enumerate(lines, start=1):
            cost = prod[sku][8]
            po_rows.append([po, i, sup, sku, qty, cost, SUPPLIERS[sup][2], po_date])
            po_lines[(po, i)] = (sku, qty, cost)
    write(out_dir / "purchase_order_lines.csv",
          ["po_number", "po_line", "supplier_id", "sku", "qty_ordered", "unit_cost_usd", "incoterm", "po_date"], po_rows)

    # shipments and shipment lines (everything ordered was shipped in this sample)
    write(out_dir / "shipments.csv",
          ["shipment_id", "po_number", "container_type", "ship_date", "arrival_date",
           "freight_vendor", "customs_broker", "broker_fee_usd", "insurance_usd"],
          [list(s) for s in SHIPMENTS])
    sl_rows = []
    for shp, po, *_ in SHIPMENTS:
        for (p, line), (sku, qty, _cost) in po_lines.items():
            if p == po:
                sl_rows.append([shp, po, line, sku, qty])
    write(out_dir / "shipment_lines.csv", ["shipment_id", "po_number", "po_line", "sku", "qty_shipped"], sl_rows)

    # freight charges
    write(out_dir / "freight_charges.csv",
          ["shipment_id", "charge_type", "amount_usd", "capitalize", "note"], [list(c) for c in FREIGHT_CHARGES])

    # customs entry lines: one line per shipment and tariff classification
    ce_rows, groups = [], {}
    for shp, po, line, sku, qty in sl_rows:
        hts, base = prod[sku][3], prod[sku][4]
        cost = po_lines[(po, line)][2]
        key = (shp, hts)
        groups.setdefault(key, [base, 0.0])
        groups[key][1] += qty * cost
    for n, ((shp, hts), (base, value)) in enumerate(sorted(groups.items()), start=1):
        value = r2(value)
        duty = r2(value * (base + ADDITIONAL_TARIFF_RATE))
        fees = r2(value * CUSTOMS_FEE_RATE)
        ce_rows.append([f"ENT-{1000 + n}", shp, hts, value, base, ADDITIONAL_TARIFF_RATE, duty, fees])
    write(out_dir / "customs_entry_lines.csv",
          ["entry_number", "shipment_id", "hts_code", "entered_value_usd", "base_duty_rate",
           "additional_tariff_rate", "duty_paid_usd", "customs_fees_usd"], ce_rows)

    # 3PL receipts
    arrivals = {s[0]: s[4] for s in SHIPMENTS}
    rc_rows = []
    for n, (shp, po, line, sku, qty) in enumerate(sl_rows, start=1):
        received = qty + RECEIPT_DIFFERENCES.get((shp, sku), 0)
        rc_rows.append([f"RCV-{5000 + n}", shp, sku, received, arrivals[shp], "3PL Reno"])
    write(out_dir / "receipts.csv",
          ["receipt_id", "shipment_id", "sku", "qty_received", "received_date", "warehouse"], rc_rows)

    # channel sales for one month
    cs_rows = []
    for sku, chans in PRICES.items():
        for ch, price in chans.items():
            lo, hi = UNIT_RANGES[ch]
            units = random.randint(lo, hi)
            if sku == "KIT-7":
                units = max(40, units // 12)
            t = CHANNEL_TERMS[ch]
            fulfil = KIT_DTC_FULFILLMENT if (sku == "KIT-7" and ch == "DTC") else t["fulfillment"]
            cs_rows.append(["2026-11", sku, ch, units, price, t["fee_rate"], t["allowance_rate"], fulfil])
    write(out_dir / "channel_sales.csv",
          ["period", "sku", "channel", "units_sold", "unit_price_usd", "fee_rate",
           "allowance_rate", "fulfillment_cost_per_unit"], cs_rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "landed_cost_dbt" / "seeds"))
    args = ap.parse_args()
    print("Generating illustrative data...")
    main(Path(args.out))
    print("Done.")
