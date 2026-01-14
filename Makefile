.PHONY: up down logs test clean build

export WEBHOOK_SECRET ?= testsecret
export DATABASE_URL ?= sqlite:////data/app.db
export LOG_LEVEL ?= INFO

up:
	docker compose up -d --build

down:
	docker compose down -v

logs:
	docker compose logs -f api

test:
	WEBHOOK_SECRET=testsecret pytest tests/ -v --tb=short

build:
	docker compose build

clean:
	docker compose down -v --rmi local
