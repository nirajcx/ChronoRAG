# Run ChronoRAG manually on this Mac

The normal development layout is five infrastructure containers, one existing Ollama container and four foreground programs on macOS. Only the backend and frontend are needed to open the dashboard. MCP and Celery add tool access and background jobs. Docker Desktop must be running before executing Docker commands. Each new terminal starts with the same working directory.

```sh
cd /Users/nirajsingh/Desktop/ChronoRAG
```

## Terminal 1 · Prepare the environment and start storage

```sh
docker context show
docker ps -a --filter name=ollama
docker start ollama
docker exec ollama ollama list
curl -fsS http://localhost:11434/api/tags | python3 -m json.tool
make setup
make infra-up
make migrate
docker compose ps -a
```

The verified Docker context is `desktop-linux`. The existing container is named `ollama` and the named volume `ollama` is mounted at `/root/.ollama`. Starting that container reuses its installed models. The host can reach it at `http://localhost:11434`. Docker currently publishes that port on all host interfaces. ChronoRAG publishes its own infrastructure ports on loopback. Ollama runs independently of the project's Compose file.

`make setup` is useful on a fresh checkout or after a lockfile changes. It preserves your existing private environment and synchronizes dependencies. On ordinary restarts you can skip setup. `make infra-up` starts PostgreSQL, Redis, RabbitMQ, Qdrant and Silo, waits for their health checks, then runs an initializer to create the object buckets if needed. The bucket initializer is a short-lived job. `make migrate` applies pending Alembic migrations. It also initializes the configured admin account. Repeating it preserves existing accounts and student records.

To type the commands behind these three Make targets yourself, use this sequence instead.

```sh
python3 scripts/local_env.py
uv sync --locked --all-packages
pnpm --dir frontend install --frozen-lockfile
docker compose up -d --wait postgres redis rabbitmq qdrant minio
docker compose run --rm --no-deps bucket
.venv/bin/alembic -c backend/alembic.ini upgrade head
.venv/bin/python -m app.auth
```

## Terminals 2–5 · Start the four application processes

Run each row in its own terminal at the repository root. A foreground command keeps its terminal occupied and streams logs. Choose either command in each row.

| Terminal | Shortcut | Equivalent manual command | What to look for |
|---|---|---|---|
| 2 · Backend | `make backend` | `.venv/bin/uvicorn app.main:app --host 127.0.0.1 --reload --reload-dir backend` | Startup completes on port 8000. Visit /docs for Swagger or /redoc for the API reference. |
| 3 · Dashboard | `make frontend` | `NEXT_TELEMETRY_DISABLED=1 pnpm --dir frontend run dev` | Next prints its local URL. Open http://localhost:3000/dashboard and allow the first compilation to finish. |
| 4 · Tools | `make mcp` | `.venv/bin/python -m chronorag_mcp.server` | A Streamable HTTP MCP client can connect to http://127.0.0.1:8001/mcp. Use the verifier below to send a protocol request. |
| 5 · Worker | `make worker` | `.venv/bin/celery -A app.worker:app worker -l INFO --pool=solo` | Worker logs list queues and report ready. Leave it running to consume the verification task. |

## Terminal 1 · Check what is actually working

```sh
curl -fsS http://localhost:8000/health/live
curl -fsS http://localhost:8000/health/ready | python3 -m json.tool
curl -fsS http://localhost:8000/api/v1/system/version
curl -fsS http://localhost:8000/api/v1/system/status | python3 -m json.tool
curl -fsS http://localhost:8000/api/v1/models | python3 -m json.tool
.venv/bin/python scripts/verify_stack.py
```

The verifier performs HTTP requests, discovers the MCP tools, calculates 3 out of 4 as 75%, checks service status through MCP, publishes a Celery task and waits up to 15 seconds for its Redis result. A successful run ends with `Celery returned pong via RabbitMQ and Redis`. The smoke test accepts a 503 for optional model discovery. Check the model list explicitly when validating Ollama.

| Console or service | Address on this Mac | Use |
|---|---|---|
| Dashboard | http://localhost:3000/dashboard | Sign in with your local account to see service status and manage your students. |
| RabbitMQ Management | http://localhost:15672 | Sign in with the local credentials and inspect connections, queues and consumers. |
| Silo / MinIO console | http://localhost:9001 | Inspect the documents and langfuse buckets. |
| S3-compatible API | http://localhost:19000 | Send signed S3 requests. The service listens on 9000 inside Docker. |
| Qdrant | http://localhost:6333/dashboard | Inspect vector collections. gRPC uses 6334. Collections arrive with indexing. |
| PostgreSQL / Redis / AMQP | localhost:5432 / 6379 / 5672 | Protocol-specific clients, rather than browser pages, connect to these ports. |

The local username is `admin`. Use the password you supplied, stored in the ignored root `.env`. Keep that file private. The backend encodes special characters when building connection URLs. A Compose service name such as `postgres` resolves inside the Compose network. Native programs on macOS use the published host port. Containerized application processes reach Docker Desktop's published Ollama port via `host.docker.internal:11434`.

## Use the models you already have

| Installed tag | Size reported by Ollama | Use |
|---|---:|---|
| qwen3.5:4b | 3.3 GB | Local chat. The catalog also advertises tools, thinking and vision. |
| qwen3-embedding:0.6b | 639 MB | Turn text into a 1,024-dimensional vector. |
| nomic-embed-text:latest | 274 MB | Another embedding model with 768-dimensional output. |

Model **discovery** lists installed tags. **Inference** needs an exact installed tag. The Phase 1 defaults in the current checkout select `qwen3:4b` and `bge-m3`. For a one-terminal session using your installed pair, run the following in the shell that will launch the Python process. For persistent selection, edit these two existing values in the private root `.env` and restart the consumer.

```sh
export MAIN_MODEL='qwen3.5:4b'
export EMBED_MODEL='qwen3-embedding:0.6b'
```

Test Ollama directly without starting ChronoRAG. These commands request immediate unloading after the response.

```sh
curl -fsS http://localhost:11434/api/chat -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.5:4b","messages":[{"role":"user","content":"Reply OK."}],"think":false,"stream":false,"keep_alive":0,"options":{"num_ctx":1024,"num_predict":12}}'
curl -fsS http://localhost:11434/api/embed -H 'Content-Type: application/json' \
  -d '{"model":"qwen3-embedding:0.6b","input":"A certificate of completion","keep_alive":0}' \
  | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["embeddings"][0]))'
docker exec ollama ollama ps
```

`ollama list` shows models on disk. `ollama ps` shows models currently loaded by the server. An empty second list is normal when the runtime is idle. The provider supports chat, streaming and embeddings in Python. Phase 1 exposes model discovery through FastAPI. The browser's Chat route is a planned feature. Existing Docker models need no pull step. The supplied pull script uses the native `ollama` CLI and requests downloads for missing tags.

## Stop everything you started

1. Press **Ctrl+C** in the frontend, MCP server and backend terminals. Press **Ctrl+C** once in the worker terminal and let Celery complete its warm shutdown.
2. From the repository root run `docker compose stop`. Containers and persistent named volumes stay available for the next startup.
3. To stop your separate inference service too, run `docker stop ollama`. Use `docker start ollama` next time.
4. Check `docker ps` for running containers and `docker compose ps -a` for project container state. Confirm native listeners have disappeared with the command below. Empty output means no matching TCP listeners.

```sh
lsof -nP -iTCP:3000 -iTCP:8000 -iTCP:8001 -sTCP:LISTEN
```

`make infra-down` removes the project's default containers and network while preserving named volumes. Avoid the volume-removal option when keeping database contents, objects and models.

## Optional processes and diagnosis

The native model registry runs with `.venv/bin/uvicorn app.model_registry:app --port 8002`. Visit /registry for configured reranker identifiers. The agent scaffold runs with `.venv/bin/uvicorn app.agent:app --port 8003`. Its /health/live response includes an empty workflow list. Neither is part of the six dashboard probes. See the [profile table](DEVELOPMENT.md#resource-planning) for containerized applications, graph and observability commands and memory budgets.

| Symptom | First check | Interpretation |
|---|---|---|
| Dashboard cannot fetch | Open http://localhost:8000/health/live | A working API here points toward the browser API URL or allowed CORS origin. |
| Readiness returns 503 | Read /api/v1/system/status and run `docker compose ps -a` | A required dependency failed its probe. Inspect it with `docker compose logs --tail=50 SERVICE`, replacing SERVICE with the Compose name. |
| Models endpoint returns 503 | Check `docker ps -a --filter name=ollama` and curl /api/tags on 11434 | This isolates Ollama reachability from the backend. |
| Model list works but inference fails | Compare the requested tag with `docker exec ollama ollama list` | A successful catalog query says nothing about a specific tag being installed or enough memory being available to load it. |
| Celery test times out | Read the worker terminal and RabbitMQ Management's Consumers count | A published message can wait in its queue until a worker consumes it. Check Redis if the worker reports task completion. |
| Storage alone is unavailable | Check MINIO_ENDPOINT and MINIO_PORT in .env | The native backend uses localhost:19000 on this Mac. Bucket creation also needs to have completed. |

For source-level tracing, continue with the [repository map](REPOSITORY_MAP.md).
