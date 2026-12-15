import asyncio
import random
import uuid

import httpx

DEPOSIT_URL = "http://localhost:8000/wallet/deposit"
SPIN_URL = "http://localhost:8000/spins/start"


PLAYER_IDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]


async def deposit_to_players():
    async with httpx.AsyncClient() as client:
        for player_id in range(1, 21):
            payload = {"player_id": player_id, "amount": "100.00"}
            try:
                resp = await client.post(DEPOSIT_URL, json=payload, timeout=10.0)
                resp.raise_for_status()
                print(f"[Deposit] Player {player_id}: {resp.json()}")
            except Exception as e:
                print(f"[Deposit] Player {player_id} error: {e}")


async def spin_once(client: httpx.AsyncClient, player_id: int):
    bet_amount = f"{random.uniform(1, 5):.2f}"
    payload = {
        "player_id": player_id,
        "bet_amount": bet_amount,
        "bet_id": None,
        "idem_key": f"SPIN_{uuid.uuid4()}",
    }
    try:
        resp = await client.post(SPIN_URL, json=payload, timeout=10.0)
        resp.raise_for_status()
        print(f"[Player {player_id}] Spin result:", resp.json())
    except Exception as e:
        print(f"[Player {player_id}] Error: {e}")


async def main():
    async with httpx.AsyncClient() as client:
        i = 0
        while True:
            player_id = PLAYER_IDS[i % len(PLAYER_IDS)]
            await spin_once(client, player_id)
            i += 1
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(deposit_to_players())
    asyncio.run(main())
