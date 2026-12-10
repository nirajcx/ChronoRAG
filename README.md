# ChronoRAG

ChronoRAG is a local workspace for academic and professional documents. Phase 1 provides a service dashboard, versioned API, model provider, MCP tools and a background worker. Phase 2 adds session-based login and a private student directory. Run `make migrate`, then sign in at /login with the local account initialized from .env. Open Students to add, view, edit or delete records. Document uploads are planned for Phase 3.

## Start on macOS

Install Python 3.12, uv, Node 24, pnpm 12.9.1 and Docker with Compose. Start Docker Desktop. The API uses OLLAMA_URL for model discovery and inference. On this Mac, the existing Docker container named ollama publishes port 11434. See the [terminal walkthrough](docs/TERMINAL_GUIDE.md) and [repository map](docs/REPOSITORY_MAP.md). The Python environment and frontend dependencies install inside the repository.

```sh
make setup
make infra-up
make migrate
```

Run each command below in its own terminal at the repository root.

```sh
make backend
make frontend
make mcp
make worker
```

Open the [dashboard](http://localhost:3000/dashboard) or [API documentation](http://localhost:8000/docs). Run `make health` for readiness and `.venv/bin/python scripts/verify_stack.py` for an end-to-end broker, API and MCP check. Run `make check` for offline code checks and `NEXT_TELEMETRY_DISABLED=1 pnpm --dir frontend run build` for the production build.

## Configuration and recovery

Setup preserves an existing private `.env`. A fresh clone generates a local password and independent signing and encryption keys. Configure credentials before the first infrastructure startup. PostgreSQL and RabbitMQ store accounts in their data volumes. Changes to environment values on an initialized volume require updating its account credentials too.

The dashboard shows each dependency's last probe result. Check `docker compose ps` and `make infra-logs` for unavailable infrastructure. If port 9000 is busy, set both `MINIO_PORT=19000` and `MINIO_ENDPOINT=localhost:19000` in `.env`, run `make infra-up` and restart the API. A 503 from the model catalog means the Ollama API could not supply its installed models. For the existing Docker installation, run `docker start ollama` and `docker exec ollama ollama list`. Run `make models` only when ready to download the core models.

`make infra-down` stops the core containers and preserves named volumes. `make clean` clears Ruff caches. See the [development guide](docs/DEVELOPMENT.md), [architecture](docs/ARCHITECTURE.md) and [roadmap](docs/ROADMAP.md).
