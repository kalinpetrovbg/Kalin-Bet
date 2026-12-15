from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.deps import (
    current_balance,
    enforce_rate_limit,
    get_db,
    idem_cache_get,
    idem_cache_set,
)
from backend.app.services import (
    cache_recent_spin,
    place_bet_svc,
    record_spin_svc,
    settle_payout_svc,
)

router = APIRouter(tags=["game"])


class SpinRequest(BaseModel):
    player_id: int = Field(ge=1)
    bet_amount: Decimal | None = Field(default=None, gt=Decimal("0"))
    bet_id: str | None = None
    idem_key: str | None = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "player_id": 1,
                "bet_amount": "1.00",
                "bet_id": None,
                "idem_key": "SPIN_API",
            }
        }
    }


@router.post("/spins/start")
def start_spin(req: SpinRequest, db: Session = Depends(get_db)):
    enforce_rate_limit(req.player_id)

    # Idempotency: short-circuit on cache hit
    if req.idem_key and req.idem_key != "SPIN_API":
        cached = idem_cache_get(req.idem_key)
        if cached:
            return cached

    # One transaction for the whole request
    try:
        # 1) Ensure/Place bet
        if req.bet_id is None:
            if not req.bet_amount:
                raise HTTPException(
                    status_code=400,
                    detail="bet_amount is required when bet_id is not provided",
                )
            bet = place_bet_svc(db, player_id=req.player_id, amount=req.bet_amount)
        else:
            # Lightweight fetch of Bet by id using the annotated return of place_bet_svc
            bet_model = type(place_bet_svc.__annotations__["return"])
            bet = db.get(bet_model, req.bet_id)
            if not bet or bet.player_id != req.player_id:
                raise HTTPException(status_code=404, detail="Bet not found for player")

        # 2) Spin
        spin, reels, outcome, payout = record_spin_svc(
            db, player_id=req.player_id, bet_id=str(bet.id)
        )

        # 3) Payout (if any)
        settle_payout_svc(db, player_id=req.player_id, spin=spin, payout=payout)

        # Finalize: commit once so LOSE spins persist too
        db.commit()

    except Exception:
        db.rollback()
        raise

    # Post-commit derived balance (or you can compute pre-commit)
    balance_after = current_balance(db, req.player_id)

    resp = {
        "spin_id": str(spin.id),
        "reels": reels,
        "outcome_code": outcome,
        "bet_amount": str(bet.amount),
        "payout_amount": str(payout),
        "balance_after": str(balance_after),
    }

    cache_recent_spin(req.player_id, resp)

    if req.idem_key:
        idem_cache_set(req.idem_key, resp)

    return resp
