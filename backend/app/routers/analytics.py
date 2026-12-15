from fastapi import APIRouter, Query

from backend.app.ch import ch_query

router = APIRouter(tags=["analytics"])


@router.get("/spins/recent")
def recent_spins(limit: int = Query(20, ge=1, le=500)):
    return ch_query(
        f"""
        SELECT 
            ts, player_id, spin_id, bet_id, bet_amount, payout_amount, outcome_code
        FROM 
            spins_raw
        ORDER BY 
            ts DESC
        LIMIT {limit}
        """
    )


@router.get("/bets/recent")
def recent_bets(limit: int = Query(20, ge=1, le=500)):
    return ch_query(
        f"""
        SELECT 
            ts, player_id, bet_id, amount
        FROM 
            bets_raw
        ORDER 
            BY ts DESC
        LIMIT {limit}
        """
    )


@router.get("/payouts/recent")
def recent_payouts(limit: int = Query(20, ge=1, le=500)):
    return ch_query(
        f"""
        SELECT 
            ts, player_id, bet_id, payout_id, amount
        FROM 
            payouts_raw
        ORDER BY 
            ts DESC
        LIMIT {limit}
        """
    )
