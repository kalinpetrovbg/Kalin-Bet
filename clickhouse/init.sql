CREATE DATABASE IF NOT EXISTS casino;
USE casino;


-- ==================================================
-- 1) Destination tables (persistent)
-- ==================================================

CREATE TABLE IF NOT EXISTS casino.spins_raw
(
  ts DateTime DEFAULT now(),
  player_id UInt64,
  spin_id UUID,
  bet_id UUID,
  bet_amount Decimal(12,2),
  reels Array(UInt8),
  outcome_code String,
  payout_amount Decimal(12,2)
)
ENGINE = MergeTree
ORDER BY (ts, player_id);

CREATE TABLE IF NOT EXISTS bets_raw
(
  ts        DateTime,
  player_id UInt64,
  bet_id    UUID,
  amount    Decimal(12,2)
)
ENGINE = MergeTree
ORDER BY (ts, player_id);

CREATE TABLE IF NOT EXISTS payouts_raw
(
  ts         DateTime,
  player_id  UInt64,
  bet_id     UUID,
  payout_id  UUID,
  amount     Decimal(12,2)
)
ENGINE = MergeTree
ORDER BY (ts, player_id);


-- =========================
-- 2) Ingestion tables
-- =========================

CREATE TABLE IF NOT EXISTS casino.kafka_spins
(
  ts String,
  player_id UInt64,
  spin_id UUID,
  bet_id UUID,
  bet_amount String,
  reels Array(UInt8),
  outcome_code String,
  payout_amount String
)
ENGINE = Kafka
SETTINGS
  kafka_broker_list = 'kafka:9092',
  kafka_topic_list  = 'spin_result',
  kafka_group_name  = 'ch_spins_consumer',
  kafka_format      = 'JSONEachRow',
  kafka_num_consumers = 1;

CREATE TABLE IF NOT EXISTS casino.kafka_bet_placed
(
  ts         String,
  player_id  UInt64,
  bet_id     String,
  amount     String
)
ENGINE = Kafka
SETTINGS
  kafka_broker_list       = 'kafka:9092',
  kafka_topic_list        = 'bet_placed',
  kafka_group_name        = 'ch_bets_consumer',
  kafka_format            = 'JSONEachRow',
  kafka_num_consumers     = 1,
  kafka_skip_broken_messages = 100;

CREATE TABLE IF NOT EXISTS casino.kafka_payout_settled
(
  ts         String,
  player_id  UInt64,
  bet_id     String,
  payout_id  String,
  amount     String
)
ENGINE = Kafka
SETTINGS
  kafka_broker_list       = 'kafka:9092',
  kafka_topic_list        = 'payout_settled',
  kafka_group_name        = 'ch_payouts_consumer',
  kafka_format            = 'JSONEachRow',
  kafka_num_consumers     = 1,
  kafka_skip_broken_messages = 100;


-- ==========================================
-- 3) Materialized Views: Kafka -> MergeTree
-- ==========================================

CREATE MATERIALIZED VIEW IF NOT EXISTS casino.mv_spins_raw
TO casino.spins_raw
AS
SELECT
      parseDateTimeBestEffort(ts)    AS ts,
      player_id,
      spin_id,
      bet_id,
      toDecimal32(bet_amount, 2)     AS bet_amount,
      reels,
      outcome_code,
      toDecimal32(payout_amount, 2)  AS payout_amount
FROM casino.kafka_spins;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_bets_raw
TO bets_raw
AS
SELECT
  parseDateTimeBestEffort(ts)       AS ts,
  player_id,
  CAST(bet_id AS UUID)              AS bet_id,
  toDecimal32(amount, 2)            AS amount
FROM kafka_bet_placed;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_payouts_raw
TO payouts_raw
AS
SELECT
  parseDateTimeBestEffort(ts)       AS ts,
  player_id,
  CAST(bet_id AS UUID)              AS bet_id,
  CAST(payout_id AS UUID)           AS payout_id,
  toDecimal32(amount, 2)            AS amount
FROM kafka_payout_settled;

-- ===========================================================
-- 4) Real-time leaderboard (net profit per player)
--     Bets count as negative (money out)
--     Payouts count as positive (money in)
-- ===========================================================

CREATE TABLE IF NOT EXISTS player_profit
(
  player_id  UInt64,
  net_profit Decimal(12,2)
)
ENGINE = SummingMergeTree
ORDER BY (player_id);

-- increment with bets (negative)
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_profit_from_bets
TO player_profit
AS
SELECT
  player_id,
  -amount AS net_profit
FROM bets_raw;

-- increment with payouts (positive)
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_profit_from_payouts
TO player_profit
AS
SELECT
  player_id,
  amount AS net_profit
FROM payouts_raw;

-- convenient view for top players
CREATE OR REPLACE VIEW leaderboard_top AS
SELECT
  player_id,
  sum(net_profit) AS profit
FROM player_profit
GROUP BY player_id
ORDER BY profit DESC;

-- =============================================
-- 5) RTP hourly rollup
-- =============================================

CREATE TABLE IF NOT EXISTS rtp_hourly
(
  window_start  DateTime,
  wagered       Decimal(12,2),
  paid          Decimal(12,2),
  rtp           Decimal(9,4)
)
ENGINE = SummingMergeTree
ORDER BY window_start;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_rtp_bets_hourly
TO rtp_hourly
AS
SELECT
  toStartOfHour(ts) AS window_start,
  amount            AS wagered,
  CAST(0 AS Decimal(12,2)) AS paid,
  CAST(0 AS Decimal(9,4))  AS rtp
FROM bets_raw;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_rtp_payouts_hourly
TO rtp_hourly
AS
SELECT
  toStartOfHour(ts) AS window_start,
  CAST(0 AS Decimal(12,2)) AS wagered,
  amount            AS paid,
  CAST(0 AS Decimal(9,4))  AS rtp
FROM payouts_raw;

CREATE OR REPLACE VIEW rtp_hourly_view AS
SELECT
  window_start,
  sum(wagered) AS wagered,
  sum(paid)    AS paid,
  if(wagered = 0, CAST(0 AS Decimal(9,4)), round(paid / wagered, 4)) AS rtp
FROM rtp_hourly
GROUP BY window_start
ORDER BY window_start DESC;
