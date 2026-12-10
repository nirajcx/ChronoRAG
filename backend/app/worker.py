from celery import Celery
from kombu.entity import Exchange, Queue

from app.core.config import settings

config = settings()

app = Celery("chronorag", broker=config.broker_url, backend=config.redis_url)
queues = ("default", "ingestion", "ocr", "embeddings", "reports")
exchange = Exchange("chronorag", type="direct", durable=True)
app.conf.update(
    task_queues=[Queue(name, exchange=exchange, routing_key=name) for name in queues],
    task_routes={f"chronorag.{name}.*": {"queue": name, "routing_key": name} for name in queues},
    task_default_queue="default",
    task_default_exchange="chronorag",
    task_default_routing_key="default",
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    task_soft_time_limit=270,
    task_time_limit=300,
    worker_prefetch_multiplier=1,
    worker_concurrency=config.worker_concurrency,
    result_expires=3600,
    timezone="UTC",
    enable_utc=True,
)


@app.task(
    name="chronorag.default.ping",
    autoretry_for=(ConnectionError,),
    retry_backoff=True,
    max_retries=config.task_retries,
)
def ping_task() -> str:
    return "pong"
