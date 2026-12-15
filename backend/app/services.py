import json
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.deps import (
    current_balance,
    ensure_player_and_seed_credit,
    redis_client,
)
from backend.app.kafka_bus import emit_bet_event, emit_payout_event, emit_spin_event
from backend.app.logging_conf import setup_logging
from backend.app.models import Bet, Payout, Spin, WalletLedger
from backend.app.utils import compute_payout, now_utc, roll_reels

logger = setup_logging()


def place_bet_svc(db: Session, *, player_id: int, amount: Decimal) -> Bet:
    """Create Bet + ledger debit (no commit here)."""
    ensure_player_and_seed_credit(db, player_id)
    if current_balance(db, player_id) < amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    bet = Bet(player_id=player_id, amount=amount, status="PLACED")
    db.add(bet)
    db.flush()

    db.add(
        WalletLedger(
            player_id=player_id,
            amount=Decimal("-1") * amount,
            entry_type="BET_DEBIT",
            ref_id=str(bet.id),
        )
    )

    # Events are side-effects; OK to emit now since we're in a single DB tx.
    emit_bet_event(
        ts_iso=now_utc().isoformat(),
        player_id=player_id,
        bet_id=str(bet.id),
        amount=str(amount),
    )
    return bet


def record_spin_svc(
    db: Session, *, player_id: int, bet_id: str
) -> tuple[Spin, list[int], str, Decimal]:
    """Create Spin for bet (no commit here)."""
    bet = db.execute(select(Bet).where(Bet.id == bet_id)).scalar_one_or_none()
    if not bet or bet.player_id != player_id:
        raise HTTPException(status_code=404, detail="Bet not found for player")

    # Prevent re-spins on same bet (also enforce with UNIQUE(bet_id) in DB)
    existing = db.execute(select(Spin).where(Spin.bet_id == bet.id)).scalar_one_or_none()
    if existing:
        return existing, existing.reels, existing.outcome_code, existing.payout_amount

    reels = roll_reels()
    payout = compute_payout(reels, bet.amount)
    outcome = "WIN" if payout > 0 else "LOSE"

    spin = Spin(
        bet_id=bet.id,
        player_id=player_id,
        reels=reels,
        outcome_code=outcome,
        payout_amount=payout,
    )
    db.add(spin)
    db.flush()

    emit_spin_event(
        ts_iso=now_utc().isoformat(),
        player_id=player_id,
        spin_id=str(spin.id),
        bet_id=str(bet.id),
        bet_amount=str(bet.amount),
        reels=reels,
        outcome_code=outcome,
        payout_amount=str(payout),
    )
    return spin, reels, outcome, payout


def settle_payout_svc(
    db: Session, *, player_id: int, spin: Spin, payout: Decimal
) -> Payout | None:
    """If payout > 0, create Payout + ledger credit (no commit here)."""
    if payout <= 0:
        return None

    pay = Payout(spin_id=spin.id, player_id=player_id, amount=payout)
    db.add(pay)
    db.flush()

    db.add(
        WalletLedger(
            player_id=player_id,
            amount=payout,
            entry_type="PAYOUT_CREDIT",
            ref_id=str(pay.id),
        )
    )

    emit_payout_event(
        ts_iso=now_utc().isoformat(),
        player_id=player_id,
        bet_id=str(spin.bet_id),
        payout_id=str(pay.id),
        amount=str(payout),
    )
    return pay


def cache_recent_spin(player_id: int, payload: dict):
    """Pushes the latest spin result into a Redis list keyed by player_id."""
    try:
        key = f"spins:{player_id}"
        with redis_client.pipeline(transaction=False) as p:
            p.lpush(key, json.dumps(payload, default=str))
            p.ltrim(key, 0, 49)
            p.expire(key, 3600)
            p.execute()
    except Exception:
        logger.warning("recent_spins_cache_failed", exc_info=True)
