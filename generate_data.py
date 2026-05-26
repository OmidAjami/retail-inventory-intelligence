import pandas as pd
import numpy as np
import sqlite3
import random
from datetime import datetime, timedelta

np.random.seed(42)
random.seed(42)

# ── CONFIG ────────────────────────────────────────────────────────────────────
START_DATE    = datetime(2024, 1, 1)
END_DATE      = datetime(2024, 12, 31)
NUM_PRODUCTS  = 80
NUM_STORES    = 8

# ── REFERENCE DATA ────────────────────────────────────────────────────────────
categories = [
    {"category_id": "C01", "name": "Grocery",     "reorder_lead_days": 3,  "target_days_supply": 14},
    {"category_id": "C02", "name": "Electronics", "reorder_lead_days": 7,  "target_days_supply": 30},
    {"category_id": "C03", "name": "Apparel",     "reorder_lead_days": 10, "target_days_supply": 45},
    {"category_id": "C04", "name": "Home and Garden","reorder_lead_days": 7, "target_days_supply": 30},
    {"category_id": "C05", "name": "Pharmacy",    "reorder_lead_days": 2,  "target_days_supply": 21},
    {"category_id": "C06", "name": "Frozen Foods","reorder_lead_days": 2,  "target_days_supply": 10},
]

stores = [
    {"store_id": "S01", "name": "Toronto Downtown",  "region": "Ontario",   "size": "Large"},
    {"store_id": "S02", "name": "Toronto Scarborough","region": "Ontario",   "size": "Medium"},
    {"store_id": "S03", "name": "Vancouver Main",    "region": "BC",        "size": "Large"},
    {"store_id": "S04", "name": "Calgary Centre",    "region": "Alberta",   "size": "Medium"},
    {"store_id": "S05", "name": "Montreal Est",      "region": "Quebec",    "size": "Large"},
    {"store_id": "S06", "name": "Halifax Dartmouth", "region": "Atlantic",  "size": "Small"},
    {"store_id": "S07", "name": "Winnipeg South",    "region": "Manitoba",  "size": "Medium"},
    {"store_id": "S08", "name": "Ottawa West",       "region": "Ontario",   "size": "Medium"},
]

product_names = {
    "C01": ["Whole Milk 4L","Orange Juice 1.89L","Sliced Bread","Cheddar Cheese 400g","Greek Yogurt 750g",
            "Chicken Breast 1kg","Pasta 900g","Tomato Sauce 680ml","Eggs 12pk","Butter 454g",
            "Basmati Rice 2kg","Coffee Beans 340g","Granola Bars 8pk","Oat Cereal 500g"],
    "C02": ["USB-C Cable 2m","Wireless Earbuds","Smart Watch","Bluetooth Speaker","Phone Case",
            "Laptop Stand","Webcam HD","Power Bank 10000mAh","HDMI Cable","Keyboard Wireless"],
    "C03": ["Men's T-Shirt","Women's Jeans","Running Shoes","Winter Jacket","Cotton Socks 6pk",
            "Baseball Cap","Hoodie","Yoga Pants","Work Gloves","Rain Boots"],
    "C04": ["Laundry Detergent 3L","All-Purpose Cleaner","Dish Soap 946ml","Paper Towels 6pk",
            "Toilet Paper 12pk","Garbage Bags 100pk","Light Bulbs LED 4pk","AA Batteries 16pk",
            "Mop & Bucket Set","Storage Bins 3pk"],
    "C05": ["Ibuprofen 200mg","Vitamin D 1000IU","Hand Sanitizer 500ml","Bandages Assorted",
            "Cough Syrup 250ml","Melatonin 5mg","Antacid Tablets","Sunscreen SPF50"],
    "C06": ["Frozen Pizza","Chicken Nuggets 1kg","Mixed Vegetables 750g","Ice Cream 1.65L",
            "Frozen Lasagna","Edamame 400g"],
}

# ── GENERATE PRODUCTS ─────────────────────────────────────────────────────────
products = []
pid = 1
for cat in categories:
    names = product_names[cat["category_id"]]
    for name in names:
        unit_cost = round(random.uniform(1.5, 45.0), 2)
        products.append({
            "product_id":   f"P{pid:03d}",
            "name":         name,
            "category_id":  cat["category_id"],
            "unit_cost":    unit_cost,
            "selling_price": round(unit_cost * random.uniform(1.25, 1.85), 2),
            "reorder_point": random.randint(10, 40),
            "reorder_qty":   random.randint(50, 200),
        })
        pid += 1

df_products = pd.DataFrame(products)

# ── GENERATE DAILY INVENTORY SNAPSHOTS ───────────────────────────────────────
snapshots = []
date_range = pd.date_range(START_DATE, END_DATE, freq="W")  # weekly snapshots

store_size_multiplier = {"Large": 1.5, "Medium": 1.0, "Small": 0.6}

for store in stores:
    size_mult = store_size_multiplier[store["size"]]
    for product in products:
        cat = next(c for c in categories if c["category_id"] == product["category_id"])
        base_stock = int(random.randint(30, 150) * size_mult)
        daily_sales = random.uniform(0.5, 8.0) * size_mult

        # Inject anomaly: Halifax Dartmouth has chronic low stock on Grocery
        if store["store_id"] == "S06" and product["category_id"] == "C01":
            base_stock = int(base_stock * 0.35)
            daily_sales = daily_sales * 1.2

        stock = base_stock
        for date in date_range:
            # Random demand variation
            demand = daily_sales * 7 * random.uniform(0.7, 1.4)
            # Seasonal boost: grocery/frozen up in winter
            if product["category_id"] in ["C01","C06"] and date.month in [11,12,1,2]:
                demand *= 1.3
            # Electronics boost in Nov-Dec (holiday)
            if product["category_id"] == "C02" and date.month in [11,12]:
                demand *= 1.6

            stock = max(0, stock - demand)
            reorder_triggered = int(stock <= product["reorder_point"])

            # Restock if triggered
            if reorder_triggered:
                stock += product["reorder_qty"]

            days_of_supply = round(stock / max(daily_sales, 0.1), 1)
            turnover_rate  = round(demand / max((stock + demand) / 2, 1), 4)
            stock_status   = (
                "Out of Stock" if stock == 0 else
                "Critical"     if stock <= product["reorder_point"] * 0.5 else
                "Low"          if stock <= product["reorder_point"] else
                "Overstock"    if stock > product["reorder_qty"] * 1.5 else
                "Healthy"
            )

            snapshots.append({
                "snapshot_id":      f"{store['store_id']}_{product['product_id']}_{date.strftime('%Y%m%d')}",
                "store_id":         store["store_id"],
                "product_id":       product["product_id"],
                "snapshot_date":    date.strftime("%Y-%m-%d"),
                "stock_units":      max(0, int(stock)),
                "weekly_demand":    round(demand, 1),
                "daily_sales_avg":  round(daily_sales, 2),
                "days_of_supply":   min(days_of_supply, 999),
                "turnover_rate":    turnover_rate,
                "reorder_triggered":reorder_triggered,
                "stock_status":     stock_status,
                "stock_value_cad":  round(max(0, int(stock)) * product["unit_cost"], 2),
            })

df_snapshots = pd.DataFrame(snapshots)

# ── GENERATE MONTHLY CATEGORY SUMMARY ────────────────────────────────────────
df_snap_merged = df_snapshots.merge(df_products[["product_id","category_id"]], on="product_id")
df_snap_merged["month"] = pd.to_datetime(df_snap_merged["snapshot_date"]).dt.strftime("%Y-%m")

monthly = []
for (cat_id, month), grp in df_snap_merged.groupby(["category_id","month"]):
    monthly.append({
        "category_id":        cat_id,
        "month":              month,
        "avg_stock_units":    round(grp["stock_units"].mean(), 1),
        "avg_days_of_supply": round(grp["days_of_supply"].mean(), 1),
        "avg_turnover_rate":  round(grp["turnover_rate"].mean(), 4),
        "total_stock_value":  round(grp["stock_value_cad"].sum(), 2),
        "pct_low_stock":      round((grp["stock_status"].isin(["Low","Critical","Out of Stock"])).mean() * 100, 1),
        "reorder_events":     int(grp["reorder_triggered"].sum()),
    })

df_monthly = pd.DataFrame(monthly)

# ── WRITE TO SQLITE ───────────────────────────────────────────────────────────
conn = sqlite3.connect("retail_inventory.db")
pd.DataFrame(categories).to_sql("categories",    conn, if_exists="replace", index=False)
pd.DataFrame(stores).to_sql("stores",            conn, if_exists="replace", index=False)
df_products.to_sql("products",                   conn, if_exists="replace", index=False)
df_snapshots.to_sql("inventory_snapshots",       conn, if_exists="replace", index=False)
df_monthly.to_sql("monthly_category_summary",    conn, if_exists="replace", index=False)
conn.close()

print("✓ Database created: retail_inventory.db")
print(f"  {len(products)} products | {len(stores)} stores | {len(snapshots):,} inventory snapshots")
print(f"  {len(df_monthly)} monthly category rows")

# Quick validation
conn = sqlite3.connect("retail_inventory.db")
print("\n── Stock status distribution ──────────────────")
q = """
SELECT stock_status, COUNT(*) as count,
       ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM inventory_snapshots),1) as pct
FROM inventory_snapshots
GROUP BY stock_status ORDER BY count DESC
"""
print(pd.read_sql(q, conn).to_string(index=False))

print("\n── Stores with most low stock events ──────────")
q2 = """
SELECT s.name, COUNT(*) as low_stock_events
FROM inventory_snapshots i JOIN stores s ON i.store_id=s.store_id
WHERE i.stock_status IN ('Low','Critical','Out of Stock')
GROUP BY s.name ORDER BY low_stock_events DESC
"""
print(pd.read_sql(q2, conn).to_string(index=False))
conn.close()
