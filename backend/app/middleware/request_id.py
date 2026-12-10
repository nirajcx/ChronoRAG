import logging
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response


async def request_id(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request.state.request_id = uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    logging.getLogger("chronorag").info(
        "%s %s %s",
        request.method,
        request.url.path,
        response.status_code,
        extra={"request_id": request.state.request_id},
    )
    return response
