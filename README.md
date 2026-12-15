# Kalin Bet Casino Platform

A prototype casino slot machine game with a modern data and analytics stack.  
The game is built with **Python** and integrates multiple data tools for storage, streaming, and analytics.

---

## Overview

The game simulates a slot machine with **4 spinners**.  
If the player hits `7777` → **Jackpot!**

- Frontend: Streamlit (simple UI for spins, live results)
- Backend: FastAPI (game logic, RNG, payouts)
- Databases: Postgres (ACID), Redis (cache), ClickHouse (analytics)
- Event backbone: Kafka (bet/spin/payout events)
- Monitoring: Prometheus, Grafana, Loki

---

## Architecture

### Components

- **Streamlit UI**
  - Simple demo UI for spins and balance display (prototype, not production-ready frontend).
- **FastAPI Game Service**
  - Create spins, calculate WIN/LOSS, compute payouts and balances.
  - Writes transactional data to Postgres.
  - Emits events to Kafka.
  - Uses Redis for idempotency, last spins, rate-limits.
  - Uses ClickHouse for analytics. Gets leaderboard data from it.
- **Postgres**
  - Keeps data for players, bets, spins, payouts, wallet ledger.
- **Redis**
  - Redis is used for rate limits, recent 5 spin results, idempotency checks.
- **Kafka**
  - Event streaming backbone (`bet_placed`, `spin_result`, `payout_settled`).
  - Enables streaming into ClickHouse.
- **ClickHouse**
  - High-volume analytics.
  - Materialized Views for hourly/daily metrics.
- **Grafana + Prometheus**
  - Metrics and dashboards.

---

### Data Flow

1. **UI → FastAPI** `POST /spins/start` request (`player_id`, `bet_amount`).  
2. FastAPI applies rate limiting and idempotency via Redis.
3. Bet placement, spin recording, and payout settlement run within a single Postgres transaction.
4. After commit: compute wallet balance, cache last spin in Redis.
4. Events produced to Kafka:
   - `bet_placed`
   - `spin_result`
   - `payout_settled`
5. Kafka → ClickHouse.
6. Prometheus scrapes app/exporters;
7. Grafana reads ClickHouse (business) + Prometheus (infra).  

---

## Database Schema

### Postgres
- `players(id, created_at, status)`
- `wallet_ledger(id, player_id, amount, entry_type, ref_id, created_at)`
- `bets(id, player_id, amount, status, created_at)`
- `spins(id, bet_id, player_id, reels INT[], outcome_code, payout_amount, created_at)`
- `payouts(id, spin_id, player_id, amount, created_at)`

## ClickHouse Schema

### 1. Destination Tables (persistent)
- **spins_raw** – spin outcomes  
- **bets_raw** – bets placed  
- **payouts_raw** – payouts settled  

### 2. Kafka Ingestion Tables
- **kafka_spins** (topic: `spin_result`)  
- **kafka_bet_placed** (topic: `bet_placed`)  
- **kafka_payout_settled** (topic: `payout_settled`)  

### 3. Analytics & Materialized Views

#### Leaderboard (net profit per player)
- **player_profit** (SummingMergeTree)  
- **mv_profit_from_bets**, **mv_profit_from_payouts**  
- **leaderboard_top** (View)  

#### RTP Hourly Rollup
- **rtp_hourly** (SummingMergeTree)  
- **mv_rtp_bets_hourly**, **mv_rtp_payouts_hourly**  
- **rtp_hourly_view** (View with RTP calculation)  

---

## Security & Fairness
 
- **Per-spin seed and nonce** can be stored for provable fairness if needed.  
- **Redis** provides strict session controls: idempotency keys, replay protection, and rate limiting.  
- **Wallet operations** are executed inside ACID Postgres transactions, ensuring consistency and preventing double spending.

---

## Architecture Diagram

![Casino Architecture](docs/casino_architecture.png)

---

## Development Setup

### Stack (dev via Docker Compose)
- FastAPI (backend)
- Streamlit (frontend)
- Postgres
- ClickHouse
- Redis
- Kafka + Schema Registry
- Prometheus + Grafana

### Commands
```bash
# Run dev stack
docker-compose up -d 
# or simply
make up

# Access services
http://localhost:8501        # Streamlit
http://localhost:8000        # FastAPI API
http://localhost:5050        # Postgres UI
http://localhost:8123/play   # ClickHouse UI
http://localhost:8085        # Kafka
http://localhost:8081        # Schema Registry
http://localhost:9090        # Prometheus
http://localhost:3000        # Grafana
