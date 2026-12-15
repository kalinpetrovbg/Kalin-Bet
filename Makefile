COMPOSE ?= docker compose
PROJECT_DIR := $(shell pwd)
PY := python

.PHONY: up down rebuild logs bash test pre-commit lint alembic-rev alembic-up ch-count ch-last all-spins last-spins kafka-topics init-clickhouse help

up:              ## Start all services
	$(COMPOSE) up -d

down:            ## Stop and remove containers
	$(COMPOSE) down

rebuild:         ## Rebuild backend image and recreate
	$(COMPOSE) build --no-cache $(BACKEND)
	$(COMPOSE) up -d --force-recreate $(BACKEND)

logs:            ## Tail backend logs
	$(COMPOSE) logs -f $(BACKEND)

bash:              ## Shell into backend container
	$(COMPOSE) exec $(BACKEND) bash

push:             ## Commits last changes and push it
	git commit -am "commit last changes"
	git push

pre-commit:             ## Run pre-commit on all files
	pre-commit run --all-files

lint:            ## Ruff lint
	ruff check

test:            ## Run tests in backend container
	$(COMPOSE) exec $(BACKEND) pytest -q

alembic-rev:     ## Create new autogen migration: make alembic-rev m="message"
	$(COMPOSE) exec $(BACKEND) alembic revision --autogenerate -m "$(m)"

alembic-up:      ## Apply latest migrations
	$(COMPOSE) exec $(BACKEND) alembic upgrade head

all-spins:        ## Count all spins in ClickHouse
	curl -u default:ch_pw "http://localhost:8123/?query=SELECT%20count()%20FROM%20casino.spins_raw"

last-spins:         ## Show last 5 spins
	curl -u default:ch_pw "http://localhost:8123/?query=SELECT%20ts,player_id,bet_amount,reels,outcome_code,payout_amount%20FROM%20casino.spins_raw%20ORDER%20BY%20ts%20DESC%20LIMIT%205%20FORMAT%20Pretty"

kafka-topics:    ## List topics
	$(COMPOSE) exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --list --bootstrap-server kafka:9092

init-clickhouse:
	docker exec -i $(kalin-bet-clickhouse-1) clickhouse-client -n < $(clickhouse/init.sql)

help:            ## Show this help
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS=":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'
