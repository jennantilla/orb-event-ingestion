# Orb TSE Technical Exercise

This script reads usage data from a CSV and sends it to Orb using the Python SDK. The input data contains aggregated transaction counts, which are converted into usage events for ingestion.

## Data Interpretation

Each row in the CSV represents aggregated usage for a specific:

- `account_id`  
- `bank_id`  
- `account_type`  
- `month`  

The CSV includes two usage columns:

- `standard` – count of standard transactions  
- `sameday` – count of same-day transactions  

To align with Orb’s event-based model, each row is transformed by the script into up to two events:

- `standard_transaction`  
- `sameday_transaction`  

Each event includes a `count` property in Orb that reflects the corresponding value from the CSV (`standard` or `sameday`). This allows Orb to track usage volume per event type independently.

## Key Decisions

### Event Modeling
Standard and same-day transactions are modeled as separate event types so they can be priced or analyzed independently. For example, same-day transactions could be billed differently than standard ones.

### Timestamp Handling
The CSV contains timestamps from February 2026. During testing, these were rejected due to Orb’s ingestion grace period.

To keep things simple in the sandbox, the script uses the current timestamp by default.

In a real-world scenario, I would preserve the original timestamps and use Orb’s backfill functionality.

### Data Cleaning
The script handles a few common CSV issues:

- Comma-separated numbers (e.g., `1,290`)  
- Empty values treated as zero  
- Rows with no usage are skipped  

Warnings are also added for potential data issues:

- Transaction IDs in scientific notation (likely caused by spreadsheet formatting)  
- Missing transaction IDs  

Since transaction IDs are used for idempotency, the script flags these rather than trying to fix them automatically.

### Idempotency
Each event uses an idempotency key based on:

`transaction_id` + `event_type`

This ensures events are unique, even when a single row generates multiple events.

## How to Run

1) Install dependencies:

```bash
pip install orb-billing python-dotenv
```

2) Create a `.env` file in the project root and add your API key:

`ORB_API_KEY="your_orb_api_key"`

3) Run the script: 
```bash
python main.py
```

## Viewing Events in Orb

After running the script:

1) Go to Developers → Events in the Orb dashboard (test mode)
2) You should see the ingested events
3) Clicking into an event shows processing details

Note: These events use `external_customer_id` and may not be tied to fully configured customers in the sandbox.

<img width="1273" height="587" alt="Screen Shot 2026-03-19 at 10 30 46 PM" src="https://github.com/user-attachments/assets/c0ba2d1c-9fe5-4db2-8d46-a4674a3df9d8" />

## Future Improvements

- Add batching for larger datasets
- Add retry logic for failed API calls
- Improve logging for better visibility
