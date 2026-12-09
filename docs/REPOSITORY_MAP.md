# How ChronoRAG Phase 1 works

Start with [the terminal guide](TERMINAL_GUIDE.md) to run the application. This guide follows the requests you can send today, then maps them to the source tree. Paths are relative to the repository root unless a section gives a narrower base.

## Follow four real requests

**1. Open the dashboard.** The browser requests / from Next.js. The root page redirects it to /dashboard. The layout renders the navigation shell and initializes a TanStack Query client. The dashboard calls fetchStatus in the browser, which sends GET /api/v1/system/status to the configured backend. The client has an eight-second deadline, validates the JSON fields, and renders loading, error or service rows. It refreshes every 30 seconds and supports manual refresh. An unavailable Ollama row is a successful API response containing an unavailable dependency. An unreachable backend produces a page-level error because there are no fresh probe results to display.

**2. Trace one status row.** Uvicorn accepts the HTTP request and passes it to FastAPI. Middleware assigns a request ID. The versioned router asks the dependency function for the service clients stored in application state. Six asynchronous probes run concurrently, each with a three-second deadline. The status response includes each service's name, whether it is required and whether it responded successfully. The dashboard counts those results. The readiness route also checks them and returns 503 when any required service is unavailable. Liveness simply reports that the API process can respond.

| Dashboard row | Operation performed | Meaning of a successful result |
|---|---|---|
| PostgreSQL | SQLAlchemy async engine checks out an asyncpg connection and executes SELECT 1 | The configured account can connect and run a query. |
| Redis | Send PING over an authenticated Redis connection | Cache and result-store connection responds. |
| RabbitMQ | Open and close an authenticated AMQP connection | Broker is reachable. The separate task smoke test proves a worker can consume a message. |
| Qdrant | HTTP GET /readyz | The vector service reports ready. |
| MinIO | Send signed bucket-exists request for DOCUMENTS_BUCKET | Storage credentials and the document bucket both work. |
| Ollama | HTTP GET /api/tags and parse the model names | The runtime can return its local model catalog. This probe runs without generating text. |

**3. Ask for a model.** GET /api/v1/models calls the same provider's models method and returns its list. A Python caller can also call chat, stream or embed with an explicit tag or configured default. The provider sends messages or input to Ollama. A semaphore limits simultaneous inference requests per provider instance. Normal chat reads the final message, streaming parses newline-delimited JSON chunks and embedding returns arrays of floats. JSON schemas and tool definitions can accompany chat requests. Executing a model-suggested tool would require a caller to dispatch it. The MCP service and provider are independent today. A future retrieval pipeline would embed passages, store vectors in Qdrant, retrieve matching passages and pass those passages to a chat model. Those steps currently have reserved packages.

**4. Run the smoke test.** The verifier acts as two clients. First it opens an MCP session, lists registered tools and calls them over Streamable HTTP. Ping and percentage calculation execute inside MCP. The status tool makes its own HTTP request to FastAPI. Next the verifier publishes chronorag.default.ping via Celery. The direct RabbitMQ exchange matches its routing key to the default queue. A separate worker receives the JSON task, runs ping_task, acknowledges it and writes the JSON result into Redis. The verifier waits for that result using the task ID. This is currently the only implemented Celery task. Visiting the dashboard does not enqueue it.

## Root and development tools

| File or directory | What it controls |
|---|---|
| README.md | Project entry point, prerequisites, startup and links to the detailed guides. |
| Makefile | Terminal shortcuts. setup synchronizes dependencies. infra-up, infra-down and infra-logs manage containers. backend, frontend, mcp and worker start foreground processes. models requests core downloads. health, migrate, test, lint, format, typecheck and check perform their named operations. clean clears Ruff caches. |
| compose.yaml | Images, isolated service network, localhost port mappings, credentials from the environment, memory limits, health checks, named volumes, initialization jobs and optional profiles. The existing Ollama container is managed separately. |
| pyproject.toml | Root uv workspace membership and local package sources, developer dependencies, Ruff rules, Pyright settings and pytest configuration. |
| uv.lock and .python-version | Exact Python dependency resolution and selected Python minor version. uv installs editable workspace packages into .venv so applications import by package name. |
| .env and .env.example | Private machine values and the shareable template. Host settings, database names, credentials, CORS origins, service addresses, model tags, limits and tracing keys live here. Only NEXT_PUBLIC_API_URL needs to reach browser code. |
| .gitignore and .dockerignore | Exclude private config, generated dependencies and builds from version control or the root Docker build context. The frontend has a separate Docker context and ignore file. |
| .editorconfig | Shared indentation, newline and charset conventions. Make recipes need tabs. |
| .pre-commit-config.yaml | Local hooks invoke Ruff lint and formatting checks on Python files. |
| .github/workflows/checks.yml | CI jobs install from lockfiles, validate Compose and check Python and frontend code. Frontend CI also builds the production application. |
| .vscode/extensions.json | Recommended editor extensions. |
| AGENTS.md | Repository instructions for future coding agents. apps/frontend/AGENTS.md adds guidance from the installed Next.js version. |
| LICENSE and .git/ | Project license and Git's local repository metadata. |
| docs/ | ARCHITECTURE.md diagrams service boundaries, DEVELOPMENT.md covers ports, profiles and workflow, ROADMAP.md orders future phases, TERMINAL_GUIDE.md covers manual operation, and REPOSITORY_MAP.md is this guide. decisions/ reserves space for architecture decision records. |

Generated directories have different lifetimes from source files. .venv/ contains installed Python tools, apps/frontend/node_modules/ contains installed JavaScript packages, .next/ inside the frontend holds generated routes and compiled output, and TypeScript may create a .tsbuildinfo cache. Python __pycache__/, .pytest_cache/ and .ruff_cache/ speed up local execution and checks. A .gitkeep tracks an otherwise empty directory. An empty __init__.py marks a Python package. These marker files have no runtime setup logic.

## Backend · apps/backend/

| Path | Responsibility |
|---|---|
| pyproject.toml and Dockerfile | Declare the chronorag-backend distribution and its dependencies. The container builds the locked Python workspace and runs Uvicorn as a non-root user. |
| app/main.py | Application factory, lifespan and shutdown. Creates a reusable SQLAlchemy engine, Redis client, MinIO client, HTTPX client and Ollama provider. Registers CORS, middleware, exception handling and routers. Disposes of clients on shutdown. |
| app/api/dependencies.py | Retrieves service objects from the current FastAPI application and yields an AsyncSession for future database-backed routes. |
| app/api/v1/router.py | Implements /health/live, /health/ready, /api/v1/system/status, /api/v1/system/version and /api/v1/models. The version endpoint reads installed package metadata. app/api/v1/endpoints/ reserves room for domain routes. |
| app/core/config.py | Caches the shared Pydantic Settings object per process. |
| app/core/logging.py and app/middleware/request_id.py | Configure JSON application logs and correlate method, path and response status with an X-Request-ID response header. |
| app/core/exceptions.py and app/core/security.py | The first logs unexpected failures and returns a generic 500 with the request ID. The second is reserved for authentication and authorization. |
| app/services/connectivity.py | Holds process-owned clients, the response model and the six real probes described above. |
| app/db/, app/models/, app/schemas/, app/repositories/, app/integrations/ | Reserved respectively for database infrastructure, persistence models, API validation types, data-access operations and external-service adapters. The implemented probe logic currently lives under services/. |
| alembic.ini, alembic/env.py, alembic/script.py.mako and alembic/versions/ | Configure migration paths, run migrations through an async engine or generate offline SQL, provide the new-revision template and hold future versioned migration scripts. No student tables exist yet. |
| tests/test_api.py | Overrides service dependencies to verify readiness behavior, endpoint contracts, version, model listing and request IDs independently of Docker. |

## Frontend · apps/frontend/

| Path | Responsibility |
|---|---|
| package.json and pnpm-lock.yaml | Declare scripts and dependencies and lock their resolved versions. pnpm provides dev, build, start, lint, format, typecheck and test commands. |
| next.config.mjs | Reads the public API address from the shell or root .env and enables standalone build output. |
| tsconfig.json and next-env.d.ts | Set strict TypeScript options and the @/ source alias, and import Next's generated framework and route types. |
| eslint.config.mjs, postcss.config.mjs and components.json | Configure lint rules, Tailwind processing through PostCSS and shadcn/ui conventions for component paths and styles. |
| Dockerfile and .dockerignore | Build with Node and pnpm, copy standalone output into a smaller runtime stage and exclude local build artifacts and environment files. |
| src/app/layout.tsx and src/app/page.tsx | Define the HTML shell and metadata, wrap page content in the shared Shell, and redirect the home route to /dashboard. |
| src/app/dashboard/page.tsx | Queries the live status API, handles pending/error/results and renders service rows. |
| src/app/[feature]/page.tsx | One parameterized route serves documents, chat, students, analytics, knowledge-graph, agents, playground and settings. It renders their planned status and rejects unknown slugs. |
| src/app/globals.css | Defines theme colors, spacing, navigation, responsive layout and service status styling. |
| src/components/shell.tsx | Sidebar links, icons, active route, theme control and the TanStack Query provider. |
| src/components/ui/button.tsx and src/lib/utils.ts | Reusable typed button and CSS class-merging helper. Class Variance Authority supplies the base style, clsx combines conditional classes and tailwind-merge resolves conflicts. |
| src/lib/navigation.ts | Central map of planned feature slugs to labels. |
| src/services/status.ts | Typed browser fetch and validation of each service record. Throws on a failed HTTP response or malformed JSON structure. |
| src/stores/theme.ts | Zustand store that persists the light/dark choice in browser storage. |
| src/features/, src/hooks/, src/types/ and public/ | Reserved for feature modules, reusable React hooks, shared TypeScript types and public static assets. |
| tests/status.test.mjs | Node's test runner checks that optional outages survive parsing and malformed responses are rejected. |

## Independent processes · services/

Each service has a pyproject.toml declaring its distribution, dependencies and source package. Each tests/ directory is a place for tests. Only the MCP directory currently contains a service-specific executable test. Python import packages live under each service's src/ directory.

| Service and files | How they work |
|---|---|
| mcp/src/chronorag_mcp/config.py and server.py | Load API address, listen host, port and path. Construct the FastMCP server, register tools and start Streamable HTTP when invoked as a module. ping returns pong. get_system_status calls the backend with a six-second timeout. |
| mcp/.../tools/analytics.py | calculate_percentage(part, total) computes 100 × part / total. A zero total is rejected. |
| mcp/.../tools/database.py, documents.py, career.py, graph.py and reports.py | Reserved modules for future scoped tools. The database module exposes no SQL execution. resources/, prompts/ and security/ reserve MCP resources, reusable prompts and access controls. |
| mcp/tests/test_tools.py and mcp/Dockerfile | In-process MCP discovery, tool results and zero-denominator tests. The image starts the HTTP server as a separate process. |
| workers/src/chronorag_workers/config.py and celery_app.py | Load broker and Redis URLs. Declare the durable direct exchange, queues, routes, UTC, JSON serialization, retry policy, late acknowledgements, prefetch, time limits and result expiry. Define ping_task. Redis results expire after one hour. |
| workers/.../tasks/ingestion.py, ocr.py, embeddings.py and reports.py | Reserved task modules for four future processing queues. workers/Dockerfile starts a Celery worker. Native development uses the solo pool, while the container uses Celery's default pool. |
| model_service/src/chronorag_models/main.py and registry.py | Serve configured reranker names at GET /registry on the optional native service. No weights are loaded by listing the registry. rerankers/, ocr/ and embeddings/ are reserved model implementation packages. |
| adk_agent/src/chronorag_adk/agent.py | An optional FastAPI process exposes liveness and the current empty workflow list. tools/ and a2a/ reserve local agent tools and agent-to-agent communication. Google ADK workflows are a later phase. |

## Reusable Python libraries · packages/

Each package has a pyproject.toml so uv can install it as a workspace distribution. A directory with only an __init__.py is an importable namespace waiting for its implementation.

| Distribution and source root | Implemented and reserved responsibilities |
|---|---|
| common/src/chronorag_common/ | config.py validates shared environment settings and constructs percent-encoded PostgreSQL, AMQP and Redis URLs. schemas/, constants/, exceptions/ and utils/ reserve shared contracts and helpers. |
| ai_core/src/chronorag_ai/ | providers/ollama.py defines ModelProvider and the Ollama HTTP implementation. llm/, embeddings/, rerankers/ and prompts/ reserve additional integrations. ai_core/tests/test_ollama.py uses a mock HTTP transport to verify tags, request bodies, structured output, embedding and streaming behavior. |
| rag/src/chronorag_rag/ | chunkers/ will split extracted text, retrievers/ will locate passages, pipelines/ will sequence retrieval and answering, vectorstores/ will adapt vector databases and citations/ will attach sources. |
| ingestion/src/chronorag_ingestion/ | parsers/ reads file formats, ocr/ is for scanned text, preprocessing/ prepares inputs, classifiers/ identifies document types, extractors/ maps fields, and validators/ checks extracted values. All six are reserved. |
| agents/src/chronorag_agents/ | supervisor/ is for coordination. document_agent/, sql_agent/, graph_agent/, analytics_agent/, verification_agent/ and report_agent/ reserve specialist packages. state/ is for shared workflow data, workflows/ for orchestration and mcp_client/ for agent access to the MCP server. |

## Infrastructure, scripts, tests and data

| Path | Purpose |
|---|---|
| infrastructure/docker/init_graph_user.py | One-shot provisioner for the optional graph profile. Authenticates to Neo4j's system database and creates the configured local user if needed. |
| infrastructure/monitoring/prometheus/prometheus.yml | Scrapes Prometheus itself and Qdrant. |
| infrastructure/monitoring/grafana/local.yml | Provisions Prometheus as Grafana's default data source. |
| infrastructure/monitoring/langfuse/, infrastructure/postgres/, infrastructure/rabbitmq/ and infrastructure/nginx/ | Reserved configuration directories. Current database, broker and Langfuse settings are in compose.yaml. Nginx is a future integration. |
| scripts/bootstrap.sh and scripts/local_env.py | Switch to repository root, initialize a private .env on first use and install Python and Node packages from lockfiles. Existing settings survive repeated setup. |
| scripts/pull_models.sh and scripts/pull_models.py | Enter the workspace, select core or all Ollama tags from configuration, inspect installed tags with the CLI and pull only missing selections. |
| scripts/healthcheck.sh | Calls liveness, system status and readiness. A failed HTTP request makes the shell command fail. |
| scripts/verify_stack.py | Live API, MCP and Celery round trip described above. Run it after launching the four application processes and infrastructure. |
| scripts/seed.py | Documents the absence of Phase 1 domain records. It performs no inserts. |
| tests/integration/, tests/e2e/ and tests/fixtures/ | Reserved for cross-service suites, user-journey tests and reusable sample inputs. Existing executable tests live beside their components. |
| evaluations/datasets/, rag/, agents/, sql/ and benchmarks/ | Reserved for evaluation datasets, retrieval/generation scoring, agent evaluation, SQL correctness and performance measurements. |
| data/uploads/, processed/ and exports/ | Reserved local directories for incoming documents, derived files and export artifacts. These folders are independent of Docker's object-storage and database volumes. |

## What persists, and what comes later

Core Compose volumes are chronorag_pg (relational data), chronorag_rabbit (broker state), chronorag_redis (cache and expiring results), chronorag_vectors (vector store) and chronorag_objects (object bytes). The separate ollama volume holds the installed model files. Optional profiles add storage for Neo4j, Prometheus, Grafana, ClickHouse and Langfuse's metadata database. Downloading dependencies, starting containers and opening the dashboard do not create student records or ingest documents.

The intended document flow is upload → object storage plus PostgreSQL metadata → queued extraction → OCR and validated text → chunks and embeddings → Qdrant retrieval → a locally generated answer with citations. Docling, PaddleOCR, PyMuPDF and OpenCV belong to extraction. LangChain splitters and Sentence Transformers or FlagEmbedding belong to retrieval and reranking. SQLGlot is planned for bounded read-only SQL validation, LangGraph for agent orchestration, Google ADK, LiteLLM and A2A for independent agent work, and Neo4j for relationship queries. The observability profile supplies local monitoring and tracing infrastructure. Application tracing and evaluation with OpenTelemetry, RAGAS, DeepEval and Locust have later roadmap phases. Each step's implementation status is tracked in ROADMAP.md.
