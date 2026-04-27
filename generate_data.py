"""
generate_data.py
Generates a synthetic e-commerce transaction dataset for RFM Analysis.
Run this script first to create the dataset before running analysis.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

random.seed(42)
np.random.seed(42)

# ── Config ──────────────────────────────────────────────────────────────────
N_CUSTOMERS   = 1000
N_TRANSACTIONS = 15000
START_DATE    = datetime(2023, 1, 1)
END_DATE      = datetime(2024, 12, 31)
OUTPUT_FILE   = os.path.join(os.path.dirname(__file__), "transactions.csv")

CATEGORIES = ["Electronics", "Clothing", "Home & Kitchen",
               "Books", "Sports", "Beauty", "Toys", "Groceries"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "UPI", "Net Banking", "Wallet"]
CITIES = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad",
          "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow"]

# ── Customer profiles (simulate realistic buying patterns) ───────────────────
def make_customers(n):
    profiles = []
    for i in range(1, n + 1):
        profile_type = np.random.choice(
            ["champion", "loyal", "at_risk", "lost"],
            p=[0.15, 0.30, 0.25, 0.30]
        )
        profiles.append({"customer_id": f"CUST{i:04d}",
                         "profile": profile_type,
                         "city": random.choice(CITIES)})
    return profiles

def date_range_for_profile(profile):
    """Champions buy recently; Lost customers haven't bought in a long time."""
    if profile == "champion":
        last = END_DATE - timedelta(days=random.randint(1, 30))
        first = last - timedelta(days=random.randint(60, 180))
    elif profile == "loyal":
        last = END_DATE - timedelta(days=random.randint(30, 90))
        first = last - timedelta(days=random.randint(90, 270))
    elif profile == "at_risk":
        last = END_DATE - timedelta(days=random.randint(90, 180))
        first = last - timedelta(days=random.randint(60, 180))
    else:  # lost
        last = END_DATE - timedelta(days=random.randint(180, 365))
        first = last - timedelta(days=random.randint(30, 120))
    return first, last

def freq_for_profile(profile):
    if profile == "champion": return random.randint(10, 30)
    if profile == "loyal":    return random.randint(5, 15)
    if profile == "at_risk":  return random.randint(3, 8)
    return random.randint(1, 4)

def amount_for_profile(profile):
    if profile == "champion": return round(random.uniform(500, 5000), 2)
    if profile == "loyal":    return round(random.uniform(300, 3000), 2)
    if profile == "at_risk":  return round(random.uniform(200, 2000), 2)
    return round(random.uniform(100, 1000), 2)

# ── Generate transactions ────────────────────────────────────────────────────
def generate():
    customers = make_customers(N_CUSTOMERS)
    rows = []
    txn_id = 1

    for cust in customers:
        first, last = date_range_for_profile(cust["profile"])
        freq = freq_for_profile(cust["profile"])

        dates = sorted([
            first + timedelta(
                seconds=random.randint(0, int((last - first).total_seconds()))
            )
            for _ in range(freq)
        ])

        for d in dates:
            rows.append({
                "transaction_id":  f"TXN{txn_id:06d}",
                "customer_id":     cust["customer_id"],
                "transaction_date": d.strftime("%Y-%m-%d"),
                "purchase_amount": amount_for_profile(cust["profile"]),
                "product_category": random.choice(CATEGORIES),
                "payment_method":  random.choice(PAYMENT_METHODS),
                "location":        cust["city"],
            })
            txn_id += 1

    df = pd.DataFrame(rows)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"✅  Dataset saved → {OUTPUT_FILE}")
    print(f"   Rows      : {len(df):,}")
    print(f"   Customers : {df['customer_id'].nunique():,}")
    print(f"   Date range: {df['transaction_date'].min()} → {df['transaction_date'].max()}")

if __name__ == "__main__":
    generate()
