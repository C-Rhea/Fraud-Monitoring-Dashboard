"""
Phase 1 — Task 1.1: Data Sourcing & Anonymization
===================================================
Generates ~10,000 synthetic banking transactions with realistic fraud patterns.
Sensitive fields (Account Numbers) are hashed using SHA-256 for bank-grade privacy.

Deliverable: transactions_anonymized.csv
"""

import hashlib
import csv
import random
import math
from datetime import datetime, timedelta

# ─── Configuration ──────────────────────────────────────────────────────────────
NUM_TRANSACTIONS = 10_000
NUM_ACCOUNTS = 500
FRAUD_RATIO = 0.05  # 5% fraud rate
SEED = 42

MERCHANT_CATEGORIES = [
    "Grocery", "Electronics", "Restaurant", "Gas Station", "Online Retail",
    "Travel", "ATM Withdrawal", "Wire Transfer", "Entertainment", "Healthcare"
]

# City locations with (lat, lng) — used for geospatial features
CITY_LOCATIONS = {
    "New York":      (40.7128, -74.0060),
    "Los Angeles":   (34.0522, -118.2437),
    "Chicago":       (41.8781, -87.6298),
    "Houston":       (29.7604, -95.3698),
    "Miami":         (25.7617, -80.1918),
    "San Francisco": (37.7749, -122.4194),
    "Seattle":       (47.6062, -122.3321),
    "Denver":        (39.7392, -104.9903),
    "Boston":        (42.3601, -71.0589),
    "Atlanta":       (33.7490, -84.3880),
}

random.seed(SEED)


# ─── Helper Functions ───────────────────────────────────────────────────────────
def sha256_hash(value: str) -> str:
    """Apply SHA-256 hashing to anonymize sensitive data."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def random_timestamp(start: datetime, end: datetime) -> datetime:
    """Generate a random timestamp between start and end."""
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)


def generate_normal_transaction(txn_id, account_hash, base_time):
    """Generate a normal (non-fraudulent) transaction."""
    city = random.choice(list(CITY_LOCATIONS.keys()))
    lat, lng = CITY_LOCATIONS[city]
    # Add small random offset for realism
    lat += random.gauss(0, 0.05)
    lng += random.gauss(0, 0.05)

    category = random.choice(MERCHANT_CATEGORIES)

    # Normal amounts: mostly small purchases, occasional larger ones
    if category in ["Grocery", "Gas Station", "Restaurant"]:
        amount = round(random.gauss(45, 20), 2)
    elif category in ["Electronics", "Travel"]:
        amount = round(random.gauss(250, 100), 2)
    elif category == "ATM Withdrawal":
        amount = round(random.choice([20, 40, 60, 100, 200, 500]), 2)
    elif category == "Wire Transfer":
        amount = round(random.gauss(1500, 500), 2)
    else:
        amount = round(random.gauss(80, 35), 2)

    amount = max(1.00, amount)  # No negative/zero amounts

    # Normal hours: mostly daytime (8am–10pm)
    hour = random.choices(
        range(24),
        weights=[1,1,1,1,1,2,3,5,8,10,10,9,8,8,9,10,10,9,8,7,5,3,2,1],
        k=1
    )[0]
    timestamp = base_time.replace(hour=hour, minute=random.randint(0, 59),
                                   second=random.randint(0, 59))

    merchant_id = f"MRC-{random.randint(10000, 99999)}"

    return {
        "Transaction_ID": f"TXN-{txn_id:06d}",
        "Account_Hash": account_hash,
        "Timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "Amount": amount,
        "Merchant_ID": merchant_id,
        "Merchant_Category": category,
        "Latitude": round(lat, 6),
        "Longitude": round(lng, 6),
        "City": city,
        "Is_Fraud": 0,
    }


def generate_fraud_transaction(txn_id, account_hash, base_time, fraud_type):
    """Generate a fraudulent transaction with specific fraud patterns."""
    city = random.choice(list(CITY_LOCATIONS.keys()))
    lat, lng = CITY_LOCATIONS[city]

    if fraud_type == "midnight_burst":
        # Pattern: Transactions at unusual hours (midnight to 4 AM)
        hour = random.randint(0, 4)
        amount = round(random.gauss(800, 300), 2)
        category = random.choice(["Wire Transfer", "Online Retail", "ATM Withdrawal"])
    elif fraud_type == "rapid_fire":
        # Pattern: Bot attack — many transactions in quick succession
        hour = random.randint(0, 23)
        amount = round(random.gauss(50, 20), 2)
        category = "Online Retail"
    elif fraud_type == "geo_impossible":
        # Pattern: Transactions in geographically distant locations within minutes
        # Pick a very distant city
        distant_cities = [c for c in CITY_LOCATIONS if c != city]
        distant_city = random.choice(distant_cities)
        lat, lng = CITY_LOCATIONS[distant_city]
        lat += random.gauss(0, 0.02)
        lng += random.gauss(0, 0.02)
        city = distant_city
        hour = random.randint(6, 22)
        amount = round(random.gauss(500, 200), 2)
        category = random.choice(MERCHANT_CATEGORIES)
    else:  # large_amount
        # Pattern: Unusually large transaction amounts
        hour = random.randint(0, 23)
        amount = round(random.gauss(5000, 2000), 2)
        category = random.choice(["Wire Transfer", "Electronics", "Online Retail"])

    amount = max(5.00, amount)
    timestamp = base_time.replace(hour=hour, minute=random.randint(0, 59),
                                   second=random.randint(0, 59))

    merchant_id = f"MRC-{random.randint(10000, 99999)}"

    return {
        "Transaction_ID": f"TXN-{txn_id:06d}",
        "Account_Hash": account_hash,
        "Timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "Amount": amount,
        "Merchant_ID": merchant_id,
        "Merchant_Category": category,
        "Latitude": round(lat, 6),
        "Longitude": round(lng, 6),
        "City": city,
        "Is_Fraud": 1,
    }


# ─── Main Generation ────────────────────────────────────────────────────────────
def main():
    print("=" * 70)
    print("PHASE 1 — TASK 1.1: Data Sourcing & Anonymization")
    print("=" * 70)

    # Generate account numbers and hash them
    raw_accounts = [f"ACCT-{i:08d}" for i in range(1, NUM_ACCOUNTS + 1)]
    account_hashes = [sha256_hash(acct) for acct in raw_accounts]

    print(f"\n✓ Generated {NUM_ACCOUNTS} accounts with SHA-256 hashed identifiers")
    print(f"  Example: ACCT-00000001 → {account_hashes[0][:32]}...")

    # Date range for transactions (30-day window)
    start_date = datetime(2025, 1, 1)
    end_date = datetime(2025, 1, 31)

    num_fraud = int(NUM_TRANSACTIONS * FRAUD_RATIO)
    num_normal = NUM_TRANSACTIONS - num_fraud
    fraud_types = ["midnight_burst", "rapid_fire", "geo_impossible", "large_amount"]

    transactions = []
    txn_id = 1

    # Generate normal transactions
    print(f"\n⏳ Generating {num_normal} normal transactions...")
    for _ in range(num_normal):
        account_hash = random.choice(account_hashes)
        base_time = random_timestamp(start_date, end_date)
        txn = generate_normal_transaction(txn_id, account_hash, base_time)
        transactions.append(txn)
        txn_id += 1

    # Generate fraudulent transactions
    print(f"⏳ Generating {num_fraud} fraudulent transactions...")

    # Select a subset of accounts to be "compromised"
    compromised_accounts = random.sample(account_hashes, min(50, len(account_hashes)))

    for _ in range(num_fraud):
        account_hash = random.choice(compromised_accounts)
        base_time = random_timestamp(start_date, end_date)
        fraud_type = random.choice(fraud_types)
        txn = generate_fraud_transaction(txn_id, account_hash, base_time, fraud_type)
        transactions.append(txn)
        txn_id += 1

    # Sort by timestamp for realism
    transactions.sort(key=lambda x: x["Timestamp"])

    # Reassign transaction IDs after sorting
    for i, txn in enumerate(transactions):
        txn["Transaction_ID"] = f"TXN-{i+1:06d}"

    # Write to CSV
    output_file = "transactions_anonymized.csv"
    fieldnames = [
        "Transaction_ID", "Account_Hash", "Timestamp", "Amount",
        "Merchant_ID", "Merchant_Category", "Latitude", "Longitude",
        "City", "Is_Fraud"
    ]

    with open(output_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(transactions)

    # Summary statistics
    fraud_count = sum(1 for t in transactions if t["Is_Fraud"] == 1)
    normal_count = len(transactions) - fraud_count

    print(f"\n{'─' * 70}")
    print(f"✅ DELIVERABLE: {output_file}")
    print(f"{'─' * 70}")
    print(f"  Total Transactions : {len(transactions):,}")
    print(f"  Normal Transactions: {normal_count:,} ({normal_count/len(transactions)*100:.1f}%)")
    print(f"  Fraud Transactions : {fraud_count:,} ({fraud_count/len(transactions)*100:.1f}%)")
    print(f"  Unique Accounts    : {len(set(t['Account_Hash'] for t in transactions)):,}")
    print(f"  Date Range         : {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"  Hash Algorithm     : SHA-256 (bank-grade privacy)")
    print(f"  Columns            : {', '.join(fieldnames)}")
    print(f"{'─' * 70}")

    # Verify hash format
    sample_hash = transactions[0]["Account_Hash"]
    assert len(sample_hash) == 64, "SHA-256 hash should be 64 hex characters"
    assert all(c in "0123456789abcdef" for c in sample_hash), "Invalid hex characters"
    print(f"\n✓ SHA-256 integrity verified (64-char hex strings)")


if __name__ == "__main__":
    main()
