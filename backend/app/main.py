import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text

from backend.app.db import engine
from backend.app.kafka_bus import flush as kafka_flush
from backend.app.logging_conf import setup_logging
from backend.app.models import Base
from backend.app.routers import (
    analytics,
    bets,
    last_spins,
    leaderboard,
    metrics,
    payouts,
    spins,
    wallet,
)

logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: wait for DB and create tables
    for attempt in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            break
        except Exception as e:
            logger.warning(
                "DB not ready, retrying...",
                extra={"attempt": attempt + 1, "error": str(e)},
            )
            await asyncio.sleep(2)
    Base.metadata.create_all(bind=engine)

    yield
    # --- Shutdown ---
    kafka_flush(5.0)
    try:
        engine.dispose()
    except Exception:
        logger.exception("Engine dispose failed")


app = FastAPI(title="Casino Game Service", lifespan=lifespan)

Instrumentator().instrument(app)

# Routers
app.include_router(analytics.router)
app.include_router(bets.router)
app.include_router(last_spins.router)
app.include_router(leaderboard.router)
app.include_router(payouts.router)
app.include_router(metrics.router)
app.include_router(spins.router)
app.include_router(wallet.router)
