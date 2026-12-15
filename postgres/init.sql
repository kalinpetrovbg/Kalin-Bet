-- players
CREATE TABLE players (
  id           BIGINT PRIMARY KEY,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  status       TEXT NOT NULL DEFAULT 'active'
);

-- bets
CREATE TABLE bets (
  id           UUID PRIMARY KEY,
  player_id    BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  amount       NUMERIC(12,2) NOT NULL,
  status       TEXT NOT NULL DEFAULT 'PENDING',
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (amount > 0)
);

-- spins
CREATE TABLE spins (
  id             UUID PRIMARY KEY,
  bet_id         UUID NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
  player_id      BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  reels          INT[] NOT NULL,
  outcome_code   TEXT NOT NULL,
  payout_amount  NUMERIC(12,2) NOT NULL DEFAULT 0,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_spins_bet UNIQUE (bet_id),
  CHECK (cardinality(reels) = 4),
  CHECK (NOT EXISTS (SELECT 1 FROM unnest(reels) r WHERE r < 0 OR r > 9)),
  CHECK (outcome_code IN ('WIN','LOSE')),
  CHECK (payout_amount >= 0)
);

-- payouts
CREATE TABLE payouts (
  id          UUID PRIMARY KEY,
  spin_id     UUID NOT NULL REFERENCES spins(id) ON DELETE CASCADE,
  player_id   BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  amount      NUMERIC(12,2) NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_payouts_spin UNIQUE (spin_id),
  CHECK (amount >= 0)
);

-- wallet_ledger
CREATE TABLE wallet_ledger (
  id          UUID PRIMARY KEY,
  player_id   BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  amount      NUMERIC(12,2) NOT NULL,
  entry_type  TEXT NOT NULL,
  ref_id      TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_bets_player_created       ON bets (player_id, created_at);
CREATE INDEX IF NOT EXISTS idx_bets_status_created       ON bets (status, created_at);
CREATE INDEX IF NOT EXISTS idx_spins_player_created      ON spins (player_id, created_at);
CREATE INDEX IF NOT EXISTS idx_payouts_player_created    ON payouts (player_id, created_at);
CREATE INDEX IF NOT EXISTS idx_wallet_player_created     ON wallet_ledger (player_id, created_at);
