"""Recruiter note: first-boot setup, so deploying the backend alone gives a working product.
On startup it (1) trains the categorizer if no model file exists, (2) creates the demo family
(demo@familyfinance.dev / demo1234) with a year of synthetic spending and price history, and
(3) refreshes that demo data when it has gone stale (a free host may keep the database for months).
Everything is idempotent: running it twice changes nothing."""
import logging
import re
from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..config import DEFAULT_BUDGETS, DEMO_EMAIL, DEMO_PASSWORD, MODEL_PATH
from ..models import Budget, Family, PricePoint, Transaction, User
from ..security import hash_password
from . import categorizer, synthetic
from .cleaning import normalize_merchant

log = logging.getLogger("familyfinance.seed")
STALE_AFTER_DAYS = 20
GENERATED = ("demo", "pipeline")  # sources written by this module and by pipeline/load_to_db.py


def train_model_if_missing(tx=None):
    """TF-IDF + logistic regression on synthetic labelled rows; same recipe as pipeline/train_categorizer.py."""
    if MODEL_PATH.exists():
        return
    try:
        import joblib
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline

        df = tx if tx is not None else synthetic.transactions()
        df = df[df["category"] != "Income"]
        model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)), LogisticRegression(max_iter=2000, C=5))
        model.fit(df["description"].map(lambda s: re.sub(r"\d+", " ", s.lower())), df["category"])
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, MODEL_PATH)
        log.info("trained categorizer -> %s", MODEL_PATH)
    except Exception:  # the app still works with keyword rules only
        log.exception("could not train the categorizer; continuing with rules only")
    categorizer.load_model()


def _load_demo_transactions(db: Session, family_id: int, tx):
    tx = tx.drop_duplicates(subset=["date", "description", "amount"])
    db.add_all(Transaction(family_id=family_id, date=r.date, description=r.description,
                           merchant=normalize_merchant(r.description), amount=float(r.amount), category=r.category,
                           txn_ref=r.txn_ref or "", source="demo", verified=False) for r in tx.itertuples())


def _load_demo_prices(db: Session, pr):
    db.add_all(PricePoint(product=r.product, store=r.store, price=float(r.price), date=r.date, source="synthetic")
               for r in pr.itertuples())


def ensure_demo_data(db: Session):
    tx = synthetic.transactions()
    train_model_if_missing(tx)

    user = db.query(User).filter_by(email=DEMO_EMAIL).first()
    if user is None:
        fam = Family(name="Demo family")
        db.add(fam)
        db.flush()
        db.add(User(name="Demo Parent", email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD), family_id=fam.id))
        db.add_all(Budget(family_id=fam.id, category=c, limit_amount=v) for c, v in DEFAULT_BUDGETS.items())
        _load_demo_transactions(db, fam.id, tx)
        log.info("created demo family with %d transactions", len(tx))
    else:
        generated = db.query(Transaction).filter(Transaction.family_id == user.family_id, Transaction.source.in_(GENERATED))
        newest = max((t.date for t in generated), default=None)
        if newest is None or newest < date.today() - timedelta(days=STALE_AFTER_DAYS):
            # only the generated rows are replaced; anything the demo user typed or uploaded is kept
            generated.delete(synchronize_session=False)
            _load_demo_transactions(db, user.family_id, tx)
            log.info("refreshed stale demo transactions")

    latest_price = db.query(PricePoint.date).filter_by(source="synthetic").order_by(PricePoint.date.desc()).limit(1).scalar()
    if latest_price is None or latest_price < date.today() - timedelta(days=3):
        db.query(PricePoint).filter_by(source="synthetic").delete()
        _load_demo_prices(db, synthetic.prices())
        log.info("loaded synthetic price history")
    db.commit()
