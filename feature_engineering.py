"""
Phase 1 — Task 1.2: Feature Engineering (Velocity & Distance)
===============================================================
Reads the anonymized transaction data and computes fraud-detection features:
  - Velocity: transactions per hour per account (rolling window)
  - Geospatial Jump: haversine distance between consecutive transactions
  - Risk Score: composite fraud risk score (0–100)

Deliverable: transactions_augmented.csv (Augmented Feature Matrix)
"""

import csv
import math
from datetime import datetime
from collections import defaultdict

INPUT_FILE = "transactions_anonymized.csv"
OUTPUT_FILE = "transactions_augmented.csv"


# ─── Haversine Distance ────────────────────────────────────────────────────────
def haversine_km(lat1, lon1, lat2, lon2):
    """Calculate the great-circle distance between two points on Earth (km)."""
    R = 6371.0  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


# ─── Main Processing ───────────────────────────────────────────────────────────
def main():
    print("=" * 70)
    print("PHASE 1 — TASK 1.2: Feature Engineering (Velocity & Distance)")
    print("=" * 70)

    # Read transactions
    with open(INPUT_FILE, "r") as f:
        reader = csv.DictReader(f)
        transactions = list(reader)

    print(f"\n✓ Loaded {len(transactions):,} transactions from {INPUT_FILE}")

    # Convert types
    for txn in transactions:
        txn["Amount"] = float(txn["Amount"])
        txn["Latitude"] = float(txn["Latitude"])
        txn["Longitude"] = float(txn["Longitude"])
        txn["Is_Fraud"] = int(txn["Is_Fraud"])
        txn["_datetime"] = datetime.strptime(txn["Timestamp"], "%Y-%m-%d %H:%M:%S")

    # Sort by account then timestamp
    transactions.sort(key=lambda x: (x["Account_Hash"], x["_datetime"]))

    # ── Group transactions by account ────────────────────────────────────────
    account_txns = defaultdict(list)
    for txn in transactions:
        account_txns[txn["Account_Hash"]].append(txn)

    print(f"✓ Grouped into {len(account_txns):,} unique accounts")

    # ── Feature 1: Velocity (transactions per hour) ──────────────────────────
    print("\n⏳ Computing Velocity (transactions per hour)...")
    VELOCITY_WINDOW_HOURS = 1  # 1-hour rolling window

    for account, txns in account_txns.items():
        for i, txn in enumerate(txns):
            # Count transactions within the velocity window
            window_start = txn["_datetime"]
            count = 0
            for j in range(max(0, i - 50), i + 1):  # Look back up to 50 txns
                time_diff = (txn["_datetime"] - txns[j]["_datetime"]).total_seconds() / 3600
                if 0 <= time_diff <= VELOCITY_WINDOW_HOURS:
                    count += 1
            txn["Velocity_Per_Hour"] = count

    # ── Feature 2: Geospatial Jump (km) ──────────────────────────────────────
    print("⏳ Computing Geospatial Jump (distance between consecutive transactions)...")

    for account, txns in account_txns.items():
        txns[0]["Geo_Jump_Km"] = 0.0
        txns[0]["Time_Gap_Hours"] = 0.0
        txns[0]["Speed_KmH"] = 0.0

        for i in range(1, len(txns)):
            distance = haversine_km(
                txns[i-1]["Latitude"], txns[i-1]["Longitude"],
                txns[i]["Latitude"], txns[i]["Longitude"]
            )
            time_gap = (txns[i]["_datetime"] - txns[i-1]["_datetime"]).total_seconds() / 3600

            txn_speed = distance / time_gap if time_gap > 0 else 0.0

            txns[i]["Geo_Jump_Km"] = round(distance, 2)
            txns[i]["Time_Gap_Hours"] = round(time_gap, 4)
            txns[i]["Speed_KmH"] = round(txn_speed, 2)

    # ── Feature 3: Amount Deviation ──────────────────────────────────────────
    print("⏳ Computing Amount Deviation from account mean...")

    for account, txns in account_txns.items():
        amounts = [t["Amount"] for t in txns]
        mean_amt = sum(amounts) / len(amounts) if amounts else 0
        std_amt = (sum((a - mean_amt) ** 2 for a in amounts) / len(amounts)) ** 0.5 if len(amounts) > 1 else 1
        std_amt = max(std_amt, 0.01)  # Avoid division by zero

        for txn in txns:
            txn["Amount_ZScore"] = round((txn["Amount"] - mean_amt) / std_amt, 4)

    # ── Feature 4: Hour of Day ───────────────────────────────────────────────
    for txn in transactions:
        txn["Hour_Of_Day"] = txn["_datetime"].hour
        txn["Is_Night"] = 1 if txn["Hour_Of_Day"] in range(0, 6) else 0

    # ── Feature 5: Risk Score (Composite 0–100) ──────────────────────────────
    print("⏳ Computing Risk Scores (0–100)...")

    # Physically impossible travel: > 900 km/h (faster than commercial flight)
    IMPOSSIBLE_SPEED_KMH = 900

    for txn in transactions:
        score = 0.0

        # Velocity factor (high velocity = suspicious)
        velocity = txn.get("Velocity_Per_Hour", 1)
        if velocity >= 10:
            score += 30
        elif velocity >= 5:
            score += 15
        elif velocity >= 3:
            score += 5

        # Geospatial impossibility factor
        speed = txn.get("Speed_KmH", 0)
        if speed > IMPOSSIBLE_SPEED_KMH:
            score += 35
        elif speed > 500:
            score += 20
        elif speed > 200:
            score += 10

        # Amount deviation factor
        z_score = abs(txn.get("Amount_ZScore", 0))
        if z_score > 3:
            score += 25
        elif z_score > 2:
            score += 15
        elif z_score > 1.5:
            score += 5

        # Nighttime transaction factor
        if txn.get("Is_Night", 0):
            score += 10

        txn["Risk_Score"] = min(100, round(score, 1))

    # ── Write Output ─────────────────────────────────────────────────────────
    # Re-sort by Transaction_ID for consistency
    transactions.sort(key=lambda x: x["Transaction_ID"])

    output_fields = [
        "Transaction_ID", "Account_Hash", "Timestamp", "Amount",
        "Merchant_ID", "Merchant_Category", "Latitude", "Longitude",
        "City", "Is_Fraud", "Velocity_Per_Hour", "Geo_Jump_Km",
        "Time_Gap_Hours", "Speed_KmH", "Amount_ZScore",
        "Hour_Of_Day", "Is_Night", "Risk_Score"
    ]

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=output_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(transactions)

    # ── Summary ──────────────────────────────────────────────────────────────
    risk_scores = [t["Risk_Score"] for t in transactions]
    velocities = [t["Velocity_Per_Hour"] for t in transactions]
    geo_jumps = [t["Geo_Jump_Km"] for t in transactions]
    speeds = [t.get("Speed_KmH", 0) for t in transactions]

    high_risk = sum(1 for r in risk_scores if r >= 50)
    impossible_travel = sum(1 for s in speeds if s > IMPOSSIBLE_SPEED_KMH)

    print(f"\n{'─' * 70}")
    print(f"✅ DELIVERABLE: {OUTPUT_FILE}")
    print(f"{'─' * 70}")
    print(f"  Total Records       : {len(transactions):,}")
    print(f"  New Features Added  : Velocity_Per_Hour, Geo_Jump_Km, Time_Gap_Hours,")
    print(f"                        Speed_KmH, Amount_ZScore, Hour_Of_Day, Is_Night, Risk_Score")
    print(f"\n  ── Feature Statistics ──")
    print(f"  Avg Velocity/Hr     : {sum(velocities)/len(velocities):.2f}")
    print(f"  Max Velocity/Hr     : {max(velocities)}")
    print(f"  Max Geo Jump (km)   : {max(geo_jumps):,.1f}")
    print(f"  Impossible Travels  : {impossible_travel:,} (>{IMPOSSIBLE_SPEED_KMH} km/h)")
    print(f"  Avg Risk Score      : {sum(risk_scores)/len(risk_scores):.1f}")
    print(f"  High Risk (≥50)     : {high_risk:,} ({high_risk/len(transactions)*100:.1f}%)")
    print(f"{'─' * 70}")


if __name__ == "__main__":
    main()
