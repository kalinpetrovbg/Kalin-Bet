import json as json

from fastapi import APIRouter

router = APIRouter(tags=["analytics"])

from pydantic import BaseModel

from backend.app.deps import redis_client


class RecentSpin(BaseModel):
    player_id: int
    bet_amount: float
    result: str


@router.get("/player/{player_id}/spins/recent")
def recent_spins(player_id: int, limit: int = 20):
    vals = redis_client.lrange(f"spins:{player_id}", 0, max(0, limit - 1))
    parsed = [json.loads(v) for v in vals]

    # remove spin_id before returning
    for p in parsed:
        p.pop("spin_id", None)
    return parsed
