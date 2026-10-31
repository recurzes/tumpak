COMPOSE = docker compose -f docker-compose.dev.yml

.PHONY: up down

.env:
	cp .env.example .env

up: .env
	$(COMPOSE) up -d --wait

down:
	$(COMPOSE) down
