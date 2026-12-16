"""Recruiter note: all settings live here and come from environment variables,
so the same code runs on my laptop (SQLite), in Docker and on Render (PostgreSQL) without edits."""
import os
import secrets
from pathlib import Path

_db = os.getenv("DATABASE_URL", "sqlite:///./familyfinance.db")
# Render and Heroku hand out "postgres://..."; SQLAlchemy 2 only understands "postgresql://..."
if _db.startswith("postgres://"):
    _db = "postgresql://" + _db[len("postgres://"):]
DATABASE_URL = _db
# If no SECRET_KEY is set the app still starts (with a random key, so logins reset on restart).
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "720"))
DEMO_OTP = os.getenv("DEMO_OTP", "123456")  # used by the mock payment gateway only
MODEL_PATH = Path(os.getenv("MODEL_PATH", Path(__file__).resolve().parents[1] / "models" / "categorizer.joblib"))
STATIC_DIR = Path(__file__).resolve().parent / "static"  # the website, served by this same app
AUTO_SEED = os.getenv("AUTO_SEED", "1") not in ("0", "false", "False", "")  # demo family + ML model on first boot
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]
DEMO_EMAIL, DEMO_PASSWORD = "demo@familyfinance.dev", "demo1234"
DEFAULT_BUDGETS = {"Groceries": 8000, "Vegetables": 2500, "Dining": 4500, "Transport": 4500,
                   "Utilities": 5000, "Entertainment": 1000, "Shopping": 4000}
