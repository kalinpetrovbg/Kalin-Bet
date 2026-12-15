# backend/app/routers/payouts.py
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.deps import current_balance, get_db
from backend.app.models import Spin
from backend.app.services import settle_payout_svc

router = APIRouter(tags=["game"])


class SettleRequest(BaseModel):
    player_id: int
    spin_id: str
    amount: Decimal = Field(ge=Decimal("0"))


@router.post("/payouts/settle", include_in_schema=False)
def settle(req: SettleRequest, db: Session = Depends(get_db)):
    spin = db.execute(select(Spin).where(Spin.id == req.spin_id)).scalar_one_or_none()
    if not spin or spin.player_id != req.player_id:
        raise HTTPException(status_code=404, detail="Spin not found for player")
    pay = settle_payout_svc(db, player_id=req.player_id, spin=spin, payout=req.amount)
    return {
        "payout_id": str(pay.id) if pay else None,
        "player_id": req.player_id,
        "spin_id": req.spin_id,
        "amount": str(req.amount),
        "balance_after": str(current_balance(db, req.player_id)),
    }
