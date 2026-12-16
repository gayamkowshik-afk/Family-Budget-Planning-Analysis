"""Recruiter note: the synthetic-data generator now lives in backend/app/services/synthetic.py so the
website can build its own demo household on first start. This file keeps the pipeline command working."""
from common import RAW  # must come first: it puts backend/ on the import path
from app.services.synthetic import prices, transactions  # noqa: F401

if __name__ == "__main__":
    tx, pr = transactions(), prices()
    tx.to_csv(RAW / "synthetic_transactions.csv", index=False)
    pr.to_csv(RAW / "synthetic_prices.csv", index=False)
    print(f"transactions: {len(tx)} rows | prices: {len(pr)} rows")
