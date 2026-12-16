"""Recruiter note: the entry point. ONE process serves the API *and* the website, so deploying just
this backend (e.g. on Render) gives a complete working product: open the URL and log in.
API docs are at /docs; the website is at /."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (registers the tables)
from .config import AUTO_SEED, CORS_ORIGINS, STATIC_DIR
from .database import Base, SessionLocal, engine
from .routers import analytics, auth, children, prices, transactions
from .services import categorizer, seed

logging.basicConfig(level=logging.INFO)
Base.metadata.create_all(engine)
categorizer.load_model()  # loads the trained ML model if one exists


@asynccontextmanager
async def lifespan(app: FastAPI):
    if AUTO_SEED:  # builds the ML model and the demo family on first boot; safe to repeat
        with SessionLocal() as db:
            seed.ensure_demo_data(db)
    yield


app = FastAPI(title="FamilyFinance Pro API", version="1.1", lifespan=lifespan,
              description="Family budget analytics, price-timing advice and a child money wallet.")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])
for r in (auth, transactions, analytics, prices, children):
    app.include_router(r.router)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "ml_model_loaded": categorizer.model_loaded()}


# The website. Mounted last so every API route above wins; "/" serves index.html.
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="web")
