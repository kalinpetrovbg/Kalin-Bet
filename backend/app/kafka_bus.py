import json
import logging
from typing import Any, Dict

from confluent_kafka import KafkaException, Producer

from backend.app.settings import (
    KAFKA_BOOTSTRAP,
    KAFKA_TOPIC_BETS,
    KAFKA_TOPIC_PAYOUTS,
    KAFKA_TOPIC_SPINS,
)

producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP})
logger = logging.getLogger("casino")


def producer_produce(topic: str, payload: Dict[str, Any]) -> None:
    """
    Internal helper to send JSON payloads, with minimal error logging.
    """
    try:
        producer.produce(
            topic, json.dumps(payload, separators=(",", ":"), default=str).encode("utf-8")
        )
        # poll(0) to serve delivery callbacks; flush is handled at shutdown
        producer.poll(0)
    except KafkaException as e:
        logger.error(
            "kafka_produce_failed",
            extra={"topic": topic, "error": str(e), "payload": payload},
        )
        raise
    except Exception:
        logger.exception("kafka_produce_unexpected_error", extra={"topic": topic})


def emit_spin_event(
    *,
    ts_iso: str,
    player_id: int,
    spin_id: str,
    bet_id: str,
    bet_amount: str,
    reels: list[int],
    outcome_code: str,
    payout_amount: str,
) -> None:
    """
    Keeps backward compatibility with your existing producer.
    """
    payload = {
        "ts": ts_iso,
        "player_id": player_id,
        "spin_id": spin_id,
        "bet_id": bet_id,
        "bet_amount": bet_amount,
        "reels": reels,
        "outcome_code": outcome_code,
        "payout_amount": payout_amount,
    }
    producer_produce(KAFKA_TOPIC_SPINS, payload)


def emit_bet_event(
    *,
    ts_iso: str,
    player_id: int,
    bet_id: str,
    amount: str,
) -> None:
    """
    Publish when a bet is placed and the wallet is debited.
    """
    payload = {
        "ts": ts_iso,
        "player_id": player_id,
        "bet_id": bet_id,
        "amount": amount,
    }
    producer_produce(KAFKA_TOPIC_BETS, payload)


def emit_payout_event(
    *,
    ts_iso: str,
    player_id: int,
    bet_id: str,
    payout_id: str,
    amount: str,
) -> None:
    """
    Publish when a payout is settled and the wallet is credited.
    """
    payload = {
        "ts": ts_iso,
        "player_id": player_id,
        "bet_id": bet_id,
        "payout_id": payout_id,
        "amount": amount,
    }
    producer_produce(KAFKA_TOPIC_PAYOUTS, payload)


def flush(timeout: float = 5.0) -> None:
    try:
        producer.flush(timeout)
    except Exception:
        # stay silent on shutdown to avoid noisy logs
        pass
