COMPOSE = docker compose -f docker-compose.dev.yml

.PHONY: up down migrate seed

.env:
	cp .env.example .env

up: .env
	$(COMPOSE) up -d --wait

down:
	$(COMPOSE) down

migrate:
	cd backend && uv run alembic upgrade head

seed: migrate
	cd backend && uv run python -m scripts.seed
