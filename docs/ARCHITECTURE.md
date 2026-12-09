# Architecture

The native FastAPI process owns API contracts, async database sessions, local HTTP clients and health probes. Each probe has an independent deadline. Readiness requires the relational, cache, broker, vector and object services. Ollama availability affects model discovery independently.

```mermaid
flowchart LR
  Browser[Next.js dashboard] -->|versioned HTTP| API[FastAPI]
  Client[MCP client] -->|Streamable HTTP| MCP[FastMCP]
  MCP -->|status API| API
  API --> PG[(PostgreSQL)]
  API --> Q[(Qdrant)]
  API --> S3[(MinIO)]
  API --> Cache[(Redis)]
  API --> Broker[RabbitMQ]
  API -->|tags and inference provider| Ollama[Ollama HTTP API]
  Producer[Task producer] --> Broker --> Worker[Celery worker] --> Cache
```

The browser uses TanStack Query to refresh status and Zustand to persist its theme. FastMCP depends on the API contract. Packages under packages/common and packages/ai_core provide configuration and local model access. PostgreSQL is the primary source of truth. Qdrant will index derived vectors and object storage will hold untrusted originals. The object service uses the versioned ARM64 Silo community fork of MinIO because the original image was unavailable.

The native model service reserves a process for future Docling and PaddleOCR extraction, PyMuPDF and OpenCV preprocessing, and Sentence Transformers or FlagEmbedding reranking. The package boundary keeps large models out of API and worker startup. Planned RAG components include LangChain splitters and retrievers. LangGraph will coordinate agents and SQLGlot will validate read-only SQL. Google ADK, LiteLLM and A2A belong to a separate local agent service. These features have dedicated directories and roadmap phases.

The graph profile adds Neo4j for relationship traversal. The observability profile runs Prometheus metrics, Grafana dashboards and Langfuse web and worker processes with ClickHouse, object storage, Redis and a separate trace metadata database. OpenTelemetry instrumentation and RAGAS, DeepEval and Locust evaluations belong to the observability and performance phases.
