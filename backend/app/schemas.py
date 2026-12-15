from decimal import Decimal

from pydantic import BaseModel, Field


class SpinRequest(BaseModel):
    player_id: int = Field(ge=1)
    bet_amount: Decimal = Field(gt=Decimal("0"))


class SpinResult(BaseModel):
    spin_id: str
    reels: list[int]
    outcome_code: str
    bet_amount: Decimal
    payout_amount: Decimal
    balance_after: Decimal


class BalanceResponse(BaseModel):
    player_id: int
    balance: Decimal


class DepositRequest(BaseModel):
    player_id: int
    amount: Decimal = Field(gt=Decimal("0"))


class DepositResponse(BaseModel):
    player_id: int
    credited: Decimal
    balance: Decimal
