import json
import os

import requests
from fastapi import HTTPException

CLICKHOUSE_HOST = os.getenv("CLICKHOUSE_HOST", "clickhouse")
CLICKHOUSE_PORT = int(os.getenv("CLICKHOUSE_PORT", "8123"))
CLICKHOUSE_USER = os.getenv("CLICKHOUSE_USER", "")
CLICKHOUSE_PASSWORD = os.getenv("CLICKHOUSE_PASSWORD", "")
CLICKHOUSE_DB = os.getenv("CLICKHOUSE_DB", "casino")


def ch_query(sql: str):
    """Return list[dict] using JSONEachRow; safe for simple SELECTs."""
    url = f"http://{CLICKHOUSE_HOST}:{CLICKHOUSE_PORT}/"

    payload = f"{sql.rstrip(';')}\nFORMAT JSONEachRow"
    params = {"database": CLICKHOUSE_DB}
    if CLICKHOUSE_USER:
        params["user"] = CLICKHOUSE_USER
        params["password"] = CLICKHOUSE_PASSWORD

    r = requests.post(url, data=payload.encode("utf-8"), params=params, timeout=5)
    try:
        r.raise_for_status()
    except requests.HTTPError as e:

        detail = (e.response.text or str(e)) if e.response is not None else str(e)
        raise HTTPException(
            status_code=e.response.status_code if e.response else 502,
            detail=f"ClickHouse error: {detail[:500]}",
        )

    return [json.loads(line) for line in r.text.splitlines() if line.strip()]
