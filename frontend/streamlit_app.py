import decimal
import os
import time
import uuid

import requests
import streamlit as st
from reels import render_reels

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

SESSION = requests.Session()
SESSION.headers.update({"X-Request-ID": str(uuid.uuid4())})


def get_balance(player_id: int) -> str:
    try:
        r = SESSION.get(f"{BACKEND_URL}/wallet/balance/player/{player_id}", timeout=5)
        r.raise_for_status()
        bal = r.json().get("balance", "0.00")
        if isinstance(bal, (int, float, decimal.Decimal)):
            return f"{decimal.Decimal(str(bal)):.2f}"
        return str(bal)
    except Exception:
        return "0.00"


def format_money(x) -> str:
    return f"{decimal.Decimal(str(x)):.2f}"


def fetch_leaderboard(limit: int = 10) -> list[dict]:
    r = SESSION.get(f"{BACKEND_URL}/leaderboard", params={"limit": limit}, timeout=5)
    r.raise_for_status()
    return r.json()


def render_leaderboard():
    st.subheader("🏆 Leaderboard (Top Profit)")
    try:
        leaderboard = fetch_leaderboard(10)  # always 10 rows
        pretty_rows = []
        for r in leaderboard:
            pid = int(r.get("player_id", 0))
            profit_raw = r.get("profit", "0")
            try:
                q = decimal.Decimal(str(profit_raw))
                profit_str = f"{q:.2f}"
                profit_str = (
                    f"<b><span style='color:green'>{profit_str}</span></b>"
                    if q >= 0
                    else f"<b><span style='color:red'>{profit_str}</span></b>"
                )
            except Exception:
                profit_str = str(profit_raw)
            pretty_rows.append({"Player ID": pid, "Profit": profit_str})

        st.write(
            "<table style='width:100%; border-collapse:collapse;'>"
            "<tr><th style='text-align:left;padding:6px;'>Player ID</th>"
            "<th style='text-align:left;padding:6px;'>Profit</th></tr>"
            + "".join(
                f"<tr><td style='padding:6px'>{row['Player ID']}</td>"
                f"<td style='padding:6px'>{row['Profit']}</td></tr>"
                for row in pretty_rows
            )
            + "</table>",
            unsafe_allow_html=True,
        )
    except requests.HTTPError as e:
        try:
            detail = e.response.json().get("detail")
        except Exception:
            detail = str(e)
        st.error(f"Failed to load leaderboard: {detail}")
    except Exception as e:
        st.error(f"Failed to load leaderboard: {e}")


# -------- Page & Layout --------
st.set_page_config(page_title="🎰 Casino", page_icon="🎰", layout="wide")

# Sticky right rail
st.markdown(
    """
    <style>
      .right-rail { position: sticky; top: 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Three columns: LEFT (Wallet), CENTER (Spins + history), RIGHT (Leaderboard)
left, center, right = st.columns([1.2, 2.6, 1.2], gap="large")

# =============== LEFT: Wallet ===============
with left:
    st.subheader("💰 Wallet")
    player_id = st.number_input(
        "Player ID", min_value=1, value=1, step=1, key="player_id_top"
    )

    # choose a balance source
    if "balance_override" in st.session_state:
        balance_str = format_money(st.session_state["balance_override"])
    else:
        balance_str = get_balance(player_id)

    col_top1, col_top2 = st.columns([1, 1])
    with col_top1:
        # refresh balance from backend (keeps it live after reruns)
        balance_str = get_balance(player_id)
        st.metric("Balance", f"{balance_str}")
    with col_top2:
        topup = st.number_input(
            "Top up",
            min_value=0.1,
            value=10.0,
            step=0.5,
            format="%.2f",
            key="topup_amount_top",
        )

    if st.button("➕ Add credit", key="add_credit_btn_top", use_container_width=True):
        try:
            payload = {"player_id": int(player_id), "amount": f"{topup:.2f}"}
            r = SESSION.post(f"{BACKEND_URL}/wallet/deposit", json=payload, timeout=10)
            r.raise_for_status()
            new_balance = r.json().get("balance", balance_str)
            st.session_state["flash"] = (
                "success",
                f"Credited {topup:.2f}. New balance: {new_balance}",
            )
            st.session_state["balance_override"] = new_balance
            st.rerun()
        except requests.HTTPError as e:
            try:
                detail = e.response.json().get("detail")
            except Exception:
                detail = str(e)
            st.session_state["flash"] = ("error", f"Top up failed: {detail}")
            st.rerun()
        except Exception as e:
            st.session_state["flash"] = ("error", f"Top up failed: {e}")
            st.rerun()

# =============== CENTER: Spins + Last 5 ===============
with center:
    st.title("🎰 Four-Reel Slot")

    # render reels (animated on new spin)
    targets = st.session_state.get("last_reels", [0, 0, 0, 0])
    spin_key = st.session_state.get("spin_key", "initial")
    render_reels(targets, spin_key=spin_key, height=180)

    # show huge WIN/LOSE placeholder
    outcome_code = st.session_state.get("last_outcome")  # store this in spin handler
    if outcome_code:
        if str(outcome_code).upper() == "WIN":
            st.markdown(
                "<h1 style='text-align:center; color:limegreen; font-size:42px;'>WIN</h1>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<h1 style='text-align:center; color:crimson; font-size:42px;'>LOSE</h1>",
                unsafe_allow_html=True,
            )

    bet = st.number_input("Bet amount", min_value=0.1, value=1.0, step=0.1, format="%.2f")

    st.markdown(
        """
        <style>
        div.stButton > button:first-child {
            width:200px;
            height:50px;
            margin:auto;
            display:block;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # now your normal button
    if st.button("SPIN", key="spin_btn"):
        st.write("Spinning...")

        try:
            payload = {"player_id": int(player_id), "bet_amount": f"{bet:.2f}"}
            r = SESSION.post(f"{BACKEND_URL}/spins/start", json=payload, timeout=10)
            r.raise_for_status()

            data = r.json()
            st.session_state["last_reels"] = data.get("reels", [0, 0, 0, 0])
            st.session_state["spin_key"] = str(uuid.uuid4())
            st.session_state["last_outcome"] = data.get("outcome_code")
            st.session_state["balance_override"] = data.get("balance_after")

            # how long to wait (matches component: base 1800ms + 3 staggers of 200ms = 2400ms)
            ANIM_TOTAL_MS = 1800 + 3 * 200
            st.session_state["await_until"] = time.time() + (ANIM_TOTAL_MS / 1000.0)

            # optional: keep your flash if you want, but it will show after the wait
            st.session_state["flash"] = (
                "success",
                f"Outcome: {data['outcome_code']} | Payout: {data['payout_amount']} | Balance: {data.get('balance_after')}",
            )

            st.rerun()

        except requests.HTTPError as e:
            try:
                detail = e.response.json().get("detail")
            except Exception:
                detail = str(e)
            st.session_state["flash"] = ("error", f"Spin failed: {detail}")
            st.rerun()
        except Exception as e:
            st.session_state["flash"] = ("error", f"Spin failed: {e}")
            st.rerun()

    # Flash message (win/lose, errors)
    flash = st.session_state.get("flash")
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        else:
            st.error(msg)
            st.rerun()

    # Last 5 spins
    try:
        hist = SESSION.get(
            f"{BACKEND_URL}/player/{player_id}/spins/recent",
            params={"limit": 5},
            timeout=5,
        ).json()

        if not hist:  # no records
            st.info("ℹ️ There are no recent spins for this player")
        else:
            key_map = {
                "reels": "Reels",
                "outcome_code": "Verdict",
                "bet_amount": "Bet",
                "payout_amount": "Payout",
                "balance_after": "Balance After",
            }
            friendly = [{key_map.get(k, k): v for k, v in row.items()} for row in hist]

            st.markdown(
                "<h3 style='text-align: center; color: #4CAF50;'>🕑 Last 5 Spins</h3>",
                unsafe_allow_html=True,
            )
            st.table(friendly)

    except Exception as e:
        st.error(f"Failed to load recent spins: {e}")

# =============== RIGHT: Leaderboard ===============
with right:
    st.header("📜 GAME Guide")
    st.markdown(
        """
        ### Win Conditions
        - **2 matching symbols** → 2x your bet  
        - **3 matching symbols** → 10x your bet  
        - **Special combo (4x 7️⃣)** → Jackpot 

        ### Lose Conditions
        - Any other combination → you lose your bet  
        """
    )

    st.markdown('<div class="right-rail">', unsafe_allow_html=True)
    render_leaderboard()
    st.markdown("</div>", unsafe_allow_html=True)
