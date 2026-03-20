import csv
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from orb import Orb

# Set to False to use original timestamps from CSV.
# Note: historical timestamps may be rejected by Orb due to grace period limits.
USE_CURRENT_TIMESTAMP = True

load_dotenv()
api_key = os.getenv("ORB_API_KEY")

client = Orb(api_key=api_key)

# Helpers 

def get_timestamp(month_str):
    if USE_CURRENT_TIMESTAMP:
        return datetime.now(timezone.utc).isoformat()
    else:
        dt = datetime.strptime(month_str, "%m-%Y").replace(tzinfo=timezone.utc)
        return dt.isoformat()

def safe_int(value):
    """Handles empty strings and commas in numbers"""
    if not value or value.strip() == "":
        return 0
    try:
        return int(value.replace(",", ""))
    except Exception:
        return 0

# Process CSV

events = []
warnings = []

row_count = 0
skipped_zero_rows = 0

with open("orb_sample_data.csv", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        row_count += 1

        account_id = row["account_id"]
        
        # Strip whitespace from transaction ID
        transaction_id = row["transaction_id"].strip()

        # Warn if transaction ID is missing or in scientific notation. Important for idempotency.
        if not transaction_id:
            warnings.append(
                f"Missing transaction_id in row {row_count}"
            )
        elif "E+" in transaction_id or "e+" in transaction_id:
            warnings.append(
                f"Transaction ID looks like scientific notation and may be inaccurate: {transaction_id}"
            )

        standard = safe_int(row["standard"])
        sameday = safe_int(row["sameday"])

        # Skip rows with no usage
        if standard == 0 and sameday == 0:
            skipped_zero_rows += 1
            continue

        timestamp = get_timestamp(row["month"])

        event_counts = {
            "standard": standard,
            "sameday": sameday,
        }

        for event_type, count in event_counts.items():
            if count > 0:
                events.append({
                    "idempotency_key": f"{transaction_id}_{event_type}",
                    "external_customer_id": account_id,
                    "event_name": f"{event_type}_transaction",
                    "timestamp": timestamp,
                    "properties": {
                        "count": count,
                        "account_type": row["account_type"],
                        "bank_id": row["bank_id"],
                    },
                })

print("\nSummary")
print("--------")
print(f"Total rows processed: {row_count}")
print(f"Rows skipped (0 usage): {skipped_zero_rows}")
print(f"Total events created: {len(events)}")

if warnings:
    print("\nWARNINGS:")
    for w in set(warnings):
        print(f"⚠️ {w}")

# Ingest

print("\nSending events to Orb...")
try:
    client.events.ingest(events=events)
    print("✅ Events sent successfully")
except Exception as e:
    print(f"❌ Failed to send events: {e}")
