# FamilyFinance Pro

A full-stack family budget platform: it cleans messy bank statements, categorizes spending with ML,
spots unusual spends, advises **what to buy, when, and where**, and includes a consent-based
**money wallet for children**.

**Live demo:** https://family-budget-planning-analysis-1.onrender.com
Click **Try the demo family** (login `demo@familyfinance.dev` / `demo1234`). It runs on a free Render plan, so the first load after a quiet period can take 30-50 seconds while the service wakes up.

> **For recruiters (30-second version):** I built the whole data journey a data analyst owns:
> messy raw data -> cleaning -> model -> forecast -> API -> decision a family can act on.
> Every file starts with a plain-English "Recruiter note" saying what it does and why.

## What it does

| Feature | Where to look |
|---|---|
| Add spends manually, upload bank CSV, verify a payment (ID + OTP, mock gateway) | `backend/app/routers/transactions.py` |
| Data cleaning: date/amount formats, merchant names, duplicates | `backend/app/services/cleaning.py` |
| Auto-categorization: rules + ML with confidence scores | `backend/app/services/categorizer.py`, `pipeline/train_categorizer.py` |
| Savings rate, 50/30/20 check, anomalies, recurring bills, health score | `backend/app/services/insights.py` |
| Buy now / wait / stock up, with a plain-English reason | `backend/app/services/recommender.py` |
| 7-day price forecast and honest backtest | `backend/app/services/forecast.py`, `pipeline/backtest_forecast.py` |
| Offline vs online basket comparison (delivery fees included) | `backend/app/routers/prices.py` |
| Child wallet: allowance, limits, goals, coaching (no secret tracking) | `backend/app/routers/children.py` |
| Login, hashed passwords, JWT, per-family data isolation | `backend/app/security.py` |

## Architecture

```
 Browser (backend/app/static/index.html, served by the same app)
        | HTTPS + JWT
 FastAPI backend ---- routers (auth, transactions, analytics, prices, children)
        |                 |
        |            services (cleaning, categorizer, insights, forecast, recommender)
        |
 PostgreSQL (SQLite for quick local runs)
        ^
 Data pipeline (pipeline/run_pipeline.py)
   generate data -> collect prices -> clean -> train model -> backtest -> load DB
```

## Run it

The backend serves the website too, so there is nothing else to start. On first boot it trains the
categorizer, creates the demo family and loads a year of sample spending and prices.

**Deploy on Render** (this is how the live demo runs)
1. Push this repo to GitHub. In Render choose **New + > Blueprint** and pick the repo (`render.yaml` does the rest), **or** create a Web Service by hand with *Runtime* Docker (or Python), *Root Directory* `backend`.
   Python runtime: build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`.
2. Open the service URL. Click **Try the demo family**, or create your own account and use **Load sample data**.
3. Optional env vars: `SECRET_KEY` (otherwise random per start), `DATABASE_URL` (Render's `postgres://` works as-is; without it SQLite is used and data resets when the free service sleeps), see `.env.example`.

**Locally**
```bash
pip install -r backend/requirements.txt
cd backend && uvicorn app.main:app --reload     # website http://localhost:8000  |  API docs /docs
```
Demo login: `demo@familyfinance.dev` / `demo1234`. Try uploading `data/sample_statement.csv`. Demo OTP is `123456`.

**Docker (app + PostgreSQL):** `docker compose up --build`, then open http://localhost:8000.

**Optional: the full data pipeline** (writes reports, trains and backtests): `python pipeline/run_pipeline.py`.
`frontend/prototype-standalone.html` is the old offline prototype; the real website is `backend/app/static/index.html`.

**Tests:** `cd backend && pytest -q` (14 tests, also run on every push by GitHub Actions).

## Results (from the included pipeline run)

| Check | Result |
|---|---|
| Categorization on held-out rows, keyword rules only | 85.3% |
| Categorization, rules + ML hybrid (what the app uses) | 100% on synthetic data |
| 7-day price forecast vs "price stays the same" guess | Roughly tied (about 1.8% average error for both) |

Please read these honestly:
- The 100% is on **synthetic** transactions, so it proves the pipeline works, not real-world accuracy. The meaningful number is the jump from 85% to 100% on merchants the rules had never seen. Next step: label 500 real statement rows and re-test.
- The forecaster does **not** clearly beat the naive guess on smooth prices. I kept it because it ties, it is cheap, and the recommender only acts on forecasts that move more than 3%. Real mandi data with sharper swings (onion, tomato) is where it should earn its place.

## Decisions I made on purpose

- **Mock payment gateway.** A transaction ID alone cannot pull history from a bank, and India's Account Aggregator network needs an RBI-regulated licence. The mock shows the flow behind one function so a real provider can replace it.
- **No scraping of shopping sites.** It breaks their terms and fails often. Price sources are government mandi data (data.gov.in, set `DATA_GOV_API_KEY`), crowdsourced prices (`POST /prices`) and synthetic data for training.
- **Child wallet is transparent.** Parent consent *and* the child's agreement are required, and the child sees what the parent sees. This follows the spirit of India's DPDP Act 2023 on children's data.
- **Security basics:** salted password hashing, signed tokens, data scoped by `family_id`, secrets from environment variables.

## Known limits and next steps

- Demo data and prices are synthetic. Real bills (OCR) would give store-level prices.
- Tighten CORS and use a proper secret before any real deployment; add database migrations (Alembic).
- The free hosting plan sleeps when idle, and without a `DATABASE_URL` accounts you create reset when it sleeps (the demo family is rebuilt automatically).
- Next: receipt OCR, SMS parsing, Account Aggregator sandbox, Prophet/SARIMA for seasonal items, charts and a mobile app shell for the front end.

*Educational project. Insights are informational, not financial advice.*
