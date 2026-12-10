# Where to find the code

ChronoRAG has three application directories. Start a terminal at the repository root and use the Make commands below. The worker runs in its own process because it waits for background jobs. Its code and Python dependencies belong to the backend.

| Directory | Contents | Start |
|---|---|---|
| backend/ | FastAPI, database migrations, Ollama provider, Celery worker and optional agent and model-registry endpoints | `make backend` and `make worker` |
| frontend/ | Next.js dashboard, other application pages and browser-side API client | `make frontend` |
| mcp/ | Independent FastMCP server that exposes tools over HTTP | `make mcp` |

## Trace a dashboard request

1. The browser opens the Next.js dashboard. `frontend/src/app/dashboard/page.tsx` uses TanStack Query to refresh the service list every 30 seconds.
2. `frontend/src/services/status.ts` fetches the backend's versioned status endpoint. It checks that each returned entry has a name, availability and required flag.
3. `backend/app/api/v1/router.py` receives the request. `backend/app/api/dependencies.py` supplies the service clients created during startup.
4. `backend/app/services/connectivity.py` runs six concurrent checks. PostgreSQL executes SELECT 1, Redis answers PING, RabbitMQ opens an authenticated AMQP connection, Qdrant returns readiness, object storage checks for the documents bucket and Ollama lists its installed models.
5. The API returns the results to the browser. Readiness requires the first five services. Ollama can be offline while the dashboard and other dependencies are ready.

## Backend files

| Path inside backend/ | Role |
|---|---|
| app/auth.py, app/students.py, app/tables.py | Authenticate accounts, scope student queries and define the relational tables. |
| app/main.py | Creates FastAPI, manages client lifetimes and registers routers, middleware, logging and exception handling. |
| app/core/config.py | Reads the root environment, validates settings, builds database and broker URLs and caches the configuration per process. |
| app/core/logging.py, app/core/exceptions.py, app/middleware/request_id.py | Format structured logs, handle unexpected errors and attach request IDs. |
| app/api/v1/router.py, app/api/dependencies.py, app/services/connectivity.py | Handle liveness, readiness, status, version and model discovery. Provide database sessions and implement the checks described above. |
| app/ollama.py | Implements model listing, chat, streaming, structured output, tool definitions and embedding through the configured Ollama HTTP endpoint. A semaphore limits concurrent inference. |
| app/worker.py | Defines the Celery application, queues, routing, time limits and ping task. A producer sends the task to RabbitMQ, a worker consumes it and Redis stores the result. |
| app/agent.py, app/model_registry.py | Optional HTTP processes. The first reports agent liveness and the second exposes configured reranker names. |
| alembic.ini, alembic/env.py, alembic/script.py.mako, alembic/versions/ | Configure and run migrations, define the revision template and store revisions. Revision 0001 creates users, sessions and student records. |
| infra/ | init_graph_user.py provisions the optional graph account. prometheus.yml and grafana/local.yml configure the optional monitoring stack. |
| tests/ | test_api.py covers HTTP behavior. test_ollama.py checks how model requests are constructed and responses parsed. |
| pyproject.toml, Dockerfile | Define the Python distribution and build the backend container image. Compose reuses that Dockerfile for the worker and optional agent with different startup commands. |

## Frontend files

| Path inside frontend/ | Role |
|---|---|
| src/app/layout.tsx, src/app/page.tsx, src/app/globals.css | Define the shared page shell, redirect the home page and style the responsive layout. |
| src/app/login/page.tsx, src/app/students/page.tsx, src/services/workspace.ts | Sign in, manage owned student records and send credentialed requests. |
| src/app/dashboard/page.tsx, src/app/[feature]/page.tsx | Show live connectivity and planned feature pages. src/lib/navigation.ts defines feature slugs and labels. |
| src/components/shell.tsx, src/components/ui/button.tsx, src/lib/utils.ts | Provide navigation, the query provider, reusable button and styling helpers. |
| src/services/status.ts, src/stores/theme.ts | Validate API responses and persist the light/dark choice. |
| tests/status.test.mjs, public/ | Test response validation and hold public static assets. |
| package.json, pnpm-lock.yaml, tsconfig.json, next-env.d.ts | Declare scripts, locked packages and TypeScript configuration. |
| next.config.mjs, eslint.config.mjs, postcss.config.mjs, components.json | Configure Next.js, linting, Tailwind processing and UI component conventions. |
| Dockerfile, .dockerignore, AGENTS.md | Build the standalone frontend image, limit its build context and document Next.js coding guidance. |

## MCP files

`mcp/chronorag_mcp/server.py` registers three tools. Ping returns pong, calculate_percentage calls the function in tools/analytics.py, and get_system_status requests the backend's HTTP endpoint. `config.py` reads the API URL, MCP host, port and path. `mcp/tests/test_tools.py` exercises discovery and calls through an MCP client. The local pyproject.toml and Dockerfile define packaging and container startup.

## Running and maintaining the project

| Root path | Purpose |
|---|---|
| Makefile, compose.yaml | Provide terminal commands and define containers, volumes, host ports, health checks and optional profiles. Run `make infra-up` for the default infrastructure. Ollama is managed separately. |
| scripts/bootstrap.sh, scripts/local_env.py | Initialize a private environment and install the locked Python and frontend dependencies. |
| scripts/healthcheck.sh, scripts/verify_stack.py | Check health endpoints or exercise the complete API, MCP, RabbitMQ, worker and Redis flow. |
| scripts/pull_models.sh, scripts/pull_models.py | List installed Ollama tags and explicitly download selected missing models using the native CLI. |
| .env, .env.example | Store private local settings and the shareable template. The native apps read configuration from the repository root. |
| pyproject.toml, uv.lock, .python-version | Configure the two-member Python workspace, lock dependencies and select Python 3.12. |
| .github/workflows/checks.yml, .pre-commit-config.yaml | Run CI checks and configure local lint/format hooks. |
| .gitignore, .dockerignore, .editorconfig, .vscode/ | Define ignored files and editor conventions. |
| README.md, AGENTS.md, LICENSE, docs/ | Project entry point, coding instructions, license, development guides and roadmap. |

Python __init__.py files mark import packages. Docker volumes store persistent database, queue, vector and object data. The separate Ollama container stores model weights in its own volume. For terminal commands use [the startup guide](TERMINAL_GUIDE.md). For upcoming features see [the roadmap](ROADMAP.md).
