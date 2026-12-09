FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.23 /uv /usr/local/bin/uv
WORKDIR /workspace
COPY pyproject.toml uv.lock .python-version ./
COPY packages packages
COPY apps/backend apps/backend
COPY services services
RUN uv sync --all-packages --locked --no-dev && useradd --create-home chronorag
ENV PATH="/workspace/.venv/bin:${PATH}"
USER chronorag
CMD ["celery", "-A", "chronorag_workers.celery_app:app", "worker", "-l", "INFO"]
