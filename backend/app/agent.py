from fastapi import FastAPI

from app.core.exceptions import install_handlers
from app.core.responses import ERROR_RESPONSES, Success
from app.middleware.request_id import request_id

app = FastAPI(responses=ERROR_RESPONSES, title="ChronoRAG agent service")

install_handlers(app)
app.middleware("http")(request_id)


@app.get("/health/live")
def live() -> Success[dict[str, str | list[str]]]:
    return Success(data={"status": "alive", "workflows": []})
