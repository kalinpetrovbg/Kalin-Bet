#!/usr/bin/env bash
set -euo pipefail

BROKER="kafka:9092"

for topic in bet_placed spin_result payout_settled; do
  /opt/bitnami/kafka/bin/kafka-topics.sh \
    --create \
    --if-not-exists \
    --topic "$topic" \
    --bootstrap-server "$BROKER" \
    --replication-factor 1 \
    --partitions 3
  echo "Ensured topic: $topic"
done

echo "All topics ensured."
