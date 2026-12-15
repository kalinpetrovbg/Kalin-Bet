from fastapi import APIRouter, Query

from backend.app.ch import ch_query

router = APIRouter(tags=["analytics"])


@router.get("/leaderboard")
def top_players(limit: int = Query(10, ge=1, le=100)):
    rows = ch_query(
        f"""
            SELECT 
                player_id, profit
            FROM 
                leaderboard_top
            ORDER BY 
                profit DESC
            LIMIT {limit}
        """
    )

    return [{"player_id": int(r["player_id"]), "profit": str(r["profit"])} for r in rows]
