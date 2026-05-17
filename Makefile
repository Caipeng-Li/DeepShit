.PHONY: deps backend frontend worker beat docker-up up down logs migrate seed test

DEEPSHIT_DATABASE_URL ?= postgresql+asyncpg://deepshit:deepshit@localhost:5432/deepshit
DEEPSHIT_REDIS_URL ?= redis://localhost:6380/0

deps:
	docker compose up -d db redis

backend:
	cd backend && DEEPSHIT_DATABASE_URL=$(DEEPSHIT_DATABASE_URL) DEEPSHIT_REDIS_URL=$(DEEPSHIT_REDIS_URL) uvicorn app.main:socket_app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && npm run dev

worker:
	cd backend && DEEPSHIT_DATABASE_URL=$(DEEPSHIT_DATABASE_URL) DEEPSHIT_REDIS_URL=$(DEEPSHIT_REDIS_URL) celery -A tasks.celery_app worker --loglevel=info

beat:
	cd backend && DEEPSHIT_DATABASE_URL=$(DEEPSHIT_DATABASE_URL) DEEPSHIT_REDIS_URL=$(DEEPSHIT_REDIS_URL) celery -A tasks.celery_app beat --loglevel=info

docker-up:
	docker compose up -d --build

up:
	$(MAKE) deps

down:
	docker compose down

logs:
	docker compose logs -f

migrate:
	cd backend && DEEPSHIT_DATABASE_URL=$(DEEPSHIT_DATABASE_URL) alembic upgrade head

seed:
	cd backend && DEEPSHIT_DATABASE_URL=$(DEEPSHIT_DATABASE_URL) DEEPSHIT_REDIS_URL=$(DEEPSHIT_REDIS_URL) python -m scripts.seed

test:
	cd backend && pytest -v
