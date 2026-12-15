# backend/app/routers/bets.py
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.deps import current_balance, get_db
from backend.app.services import place_bet_svc

router = APIRouter(tags=["game"])


class BetRequest(BaseModel):
    player_id: int
    amount: Decimal = Field(gt=Decimal("0"))


@router.post("/bets/place", include_in_schema=False)
def place_bet(req: BetRequest, db: Session = Depends(get_db)):
    bet = place_bet_svc(db, player_id=req.player_id, amount=req.amount)
    return {
        "bet_id": str(bet.id),
        "player_id": req.player_id,
        "amount": str(req.amount),
        "balance_after": str(current_balance(db, req.player_id)),
    }
