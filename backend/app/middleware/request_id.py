import logging
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.core.exceptions import unexpected


async def request_id(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request.state.request_id = uuid4().hex
    try:
        response = await call_next(request)
    except Exception as exc:
        response = unexpected(request, exc)
    response.headers["X-Request-ID"] = request.state.request_id
    if request.url.path.startswith(("/api/v1/auth/", "/api/v1/students")):
        response.headers["Cache-Control"] = "no-store"
    logging.getLogger("chronorag").info(
        "%s %s %s",
        request.method,
        request.url.path,
        response.status_code,
        extra={"request_id": request.state.request_id},
    )
    return response
