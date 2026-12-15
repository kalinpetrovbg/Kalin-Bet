from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.deps import current_balance, ensure_player_and_seed_credit, get_db
from backend.app.models import WalletLedger
from backend.app.schemas import BalanceResponse, DepositRequest, DepositResponse

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("/balance/player/{player_id}", response_model=BalanceResponse)
def get_balance(player_id: int, db: Session = Depends(get_db)):
    bal = current_balance(db, player_id)
    return BalanceResponse(player_id=player_id, balance=bal)


@router.post("/deposit", response_model=DepositResponse)
def wallet_deposit(req: DepositRequest, db: Session = Depends(get_db)):
    with db.begin():
        ensure_player_and_seed_credit(db, req.player_id)

        db.add(
            WalletLedger(
                player_id=req.player_id,
                amount=req.amount,
                entry_type="DEPOSIT",
                ref_id="DEPOSIT_API",
            )
        )
    bal = current_balance(db, req.player_id)
    return DepositResponse(player_id=req.player_id, credited=req.amount, balance=bal)
