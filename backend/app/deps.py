import json
from decimal import Decimal
from time import time

import redis
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.db import SessionLocal
from backend.app.models import Player, WalletLedger
from backend.app.settings import REDIS_DB, REDIS_HOST, REDIS_PORT

redis_client = redis.Redis(
    host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True
)


def get_db():
    with SessionLocal() as session:
        yield session


def ensure_player_and_seed_credit(db: Session, player_id: int) -> None:
    """Create a player if not exists and give starter credit of 0.00."""
    p = db.get(Player, player_id)
    if p is None:
        p = Player(id=player_id)
        db.add(p)
        db.flush()
        db.add(
            WalletLedger(
                player_id=player_id,
                amount=Decimal("0.00"),
                entry_type="INIT_WALLET",
                ref_id="SEED",
            )
        )


def current_balance(db: Session, player_id: int) -> Decimal:
    res = db.execute(
        select(func.coalesce(func.sum(WalletLedger.amount), 0)).where(
            WalletLedger.player_id == player_id
        )
    ).scalar_one()
    return Decimal(res).quantize(Decimal("0.01"))


def enforce_rate_limit(player_id: int, limit: int = 10, window_sec: int = 10):
    """
    Fixed window RL: max `limit` spins per `window_sec`.
    """
    key = f"rl:{player_id}:{int(time())//window_sec}"
    count = redis_client.incr(key)
    if count == 1:
        redis_client.expire(key, window_sec)
    if count > limit:
        raise HTTPException(
            status_code=429, detail="Rate limit exceeded. Try again shortly."
        )


def idem_cache_get(key: str):
    """
    Retrieves a value from Redis to check if a request has already been processed.
    """
    if not key:
        return None
    raw = redis_client.get(f"idem:{key}")
    return json.loads(raw) if raw else None


def idem_cache_set(key: str, payload: dict, ttl_sec: int = 3600):
    """
    Store a marker in Redis that a specific request has already been processed (idempotency).
    """
    if not key:
        return
    redis_client.setex(f"idem:{key}", ttl_sec, json.dumps(payload, default=str))
