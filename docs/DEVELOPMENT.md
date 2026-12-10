# Development

Run commands at the repository root. Use Python 3.12 and the root uv workspace. Use pnpm inside frontend. Install the optional commit hooks with `.venv/bin/pre-commit install`. All host-facing services bind to loopback.

| Component | Native or published ports | Purpose |
|---|---|---|
| API | 8000 | Status, readiness, version, Swagger and ReDoc |
| Next.js | 3000 | Service dashboard |
| FastMCP | 8001/mcp | Streamable HTTP |
| Native model registry | 8002 | Configured heavyweight model identifiers |
| Agent service | 8003 | Future ADK/A2A service boundary |
| Ollama | 11434 | Local model discovery and inference |
| PostgreSQL | 5432 | Authoritative relational data |
| Redis | 6379 | Cache and expiring Celery results |
| RabbitMQ | 5672, 15672 | AMQP and management console |
| Qdrant | 6333, 6334 | REST and gRPC vector database |
| MinIO-compatible storage | 9000, 9001 | S3 API and console |
| Neo4j | 7474, 7687 | Graph browser and Bolt |
| Prometheus, Grafana, Langfuse | 9090, 3001, 3002 | Metrics and traces |

## Resource planning

The default containers have about 2.25 GiB of aggregate memory limits. Allow additional memory for Docker Desktop. Compose exposes memory overrides beside each service. Profile values below are configured ceilings, and actual use depends on workload.

| Profile | Additional memory allowance | Run |
|---|---|---|
| app | 1.5 GiB plus build overhead | docker compose --profile app up -d --build |
| workers | 512 MiB per worker | docker compose --profile workers up -d --build |
| agents | 384 MiB | docker compose --profile agents up -d --build |
| graph | 1.5 GiB | docker compose --profile graph up -d |
| observability | about 5.7 GiB | docker compose --profile observability up -d |

Stop the corresponding native processes before launching an app profile on their ports. Neo4j bootstraps its built-in `neo4j` account with the configured password. The graph profile also provisions LOCAL_USER on startup. Langfuse initializes its organization owner as `admin@chronorag.local` with the configured password. The observability profile keeps trace data in its own PostgreSQL database. If changing its bootstrap credentials, update the percent-encoded `LANGFUSE_DATABASE_URL` as well. Use matching profile flags with `docker compose down` when stopping optional services.

## Models and workers

On this Mac, run `docker start ollama` and use its published HTTP port. A separately installed native runtime can serve the same API with `ollama serve`. Use one server on port 11434. Containers reach the host at `host.docker.internal`. The provider uses a 4096-token context, one concurrent inference request per process and a configurable keep-alive. Requesting a model loads it on demand. Run `scripts/pull_models.sh core` for chat and embeddings, or `scripts/pull_models.sh all` for the full Ollama set. Rerankers use a separate native model service boundary. Start its registry with `.venv/bin/uvicorn app.model_registry:app --port 8002`.

RabbitMQ uses a durable direct exchange named `chronorag`. Its routing keys match the queues default, ingestion, ocr, embeddings and reports. Celery routes names matching `chronorag.<queue>.*` to the matching queue. A worker reserves one message per execution slot, acknowledges after execution and stores JSON results in Redis for one hour. Retryable connection failures use exponential backoff and TASK_RETRIES. Future tasks must tolerate redelivery. The native solo worker runs one task at a time. Docker workers use the prefork pool, which supports configured concurrency and soft/hard time limits.

## Change workflow

Update uv.lock with `uv lock` after Python manifest changes. Update pnpm-lock.yaml with `pnpm --dir frontend install`. Run `make format`, `make check` and the frontend build before review. Run `make migrate` to apply revisions and provision the local admin account idempotently.

## Accounts and student records

The app initializes the first account from LOCAL_USER and LOCAL_PASSWORD in the private root .env. Existing accounts retain their password hashes on repeated setup. Argon2id generates the salt and encodes it with each new password hash. Existing PBKDF2 hashes upgrade on successful login. The backend creates one async SQLAlchemy session factory at startup. Each request opens and closes its own database session. A successful login sets a 12-hour HTTP-only, SameSite=Strict cookie and stores its digest in PostgreSQL. Logout revokes it. HTTPS connections receive a Secure cookie. For local HTTP development use localhost consistently.

The authenticated Students page requires a name and accepts student number, institution and program. The API scopes every operation to the signed-in user, including admin. Operational health, status, model discovery and MCP retain their existing local interfaces. Run `CHRONORAG_DB_TESTS=1 make test` against a migrated PostgreSQL database to verify expiry, revocation, two-account isolation and persistence across app instances.

## HTTP response contract

The backend, agent and model-registry JSON endpoints return `{"ok":true,"data":...}` on success. Student creation returns 201. Student deletion and logout return 200 with null data. Clients written for the earlier v1 response shape must unwrap data and update their 204 checks.

Failures preserve HTTP status and return `{"ok":false,"error":{"code":"validation_error","message":"Check your request fields.","fields":[{"field":"body.name","message":"Field required"}]},"request_id":"..."}`. The request ID matches the X-Request-ID header. Validation errors include field paths and omit submitted values. A failed readiness check also includes its probe results under data. The OpenAPI document describes the payloads. MCP protocol messages and external service APIs keep their own formats.

Backend contract models live in backend/app/core/responses.py. Frontend types live in frontend/src/types/api.ts. Browser code calls the shared request function in frontend/src/services/api.ts, which unwraps successful responses and converts server, network, timeout and invalid-response failures into ApiError.
