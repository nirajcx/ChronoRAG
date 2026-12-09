export NEXT_TELEMETRY_DISABLED := 1
PY := .venv/bin
WEB := pnpm --dir apps/frontend
.PHONY: setup infra-up infra-down infra-logs backend frontend mcp worker models health migrate test lint format typecheck check clean
setup:
	./scripts/bootstrap.sh
infra-up:
	docker compose up -d --wait postgres redis rabbitmq qdrant minio
	docker compose run --rm --no-deps bucket
infra-down:
	docker compose down
infra-logs:
	docker compose logs -f
backend:
	$(PY)/uvicorn app.main:app --host 127.0.0.1 --reload --reload-dir apps/backend
frontend:
	$(WEB) run dev
mcp:
	$(PY)/python -m chronorag_mcp.server
worker:
	$(PY)/celery -A chronorag_workers.celery_app:app worker -l INFO --pool=solo
models:
	./scripts/pull_models.sh core
health:
	./scripts/healthcheck.sh
migrate:
	$(PY)/alembic -c apps/backend/alembic.ini upgrade head
test:
	$(PY)/pytest -q
	$(WEB) run test
lint:
	$(PY)/ruff check .
	$(WEB) run lint
format:
	$(PY)/ruff check --fix .
	$(PY)/ruff format .
	$(WEB) run format
typecheck:
	$(PY)/pyright
	$(WEB) run typecheck
check: lint typecheck test
clean:
	$(PY)/ruff clean
