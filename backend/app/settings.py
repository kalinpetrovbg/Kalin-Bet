import os

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# postgres
PG_USER = os.getenv("POSTGRES_USER", "casino")
PG_PW = os.getenv("POSTGRES_PASSWORD", "casino_pw")
PG_DB = os.getenv("POSTGRES_DB", "casino")
PG_HOST = os.getenv("POSTGRES_HOST", "postgres")
PG_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
DATABASE_URL = f"postgresql+psycopg2://{PG_USER}:{PG_PW}@{PG_HOST}:{PG_PORT}/{PG_DB}"

# redis
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# kafka
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")
KAFKA_TOPIC_SPINS = os.getenv("KAFKA_TOPIC_SPINS", "spin_result")
KAFKA_TOPIC_BETS = os.getenv("KAFKA_TOPIC_BETS", "bet_placed")
KAFKA_TOPIC_PAYOUTS = os.getenv("KAFKA_TOPIC_PAYOUTS", "payout_settled")
