import logging

from fastapi import Request
from fastapi.responses import JSONResponse


async def unexpected(request: Request, exc: Exception) -> JSONResponse:
    trace = getattr(request.state, "request_id", "unknown")
    logging.getLogger("chronorag").error(
        "Unhandled %s", type(exc).__name__, extra={"request_id": trace}
    )
    return JSONResponse(
        {"detail": "Internal server error", "request_id": trace},
        status_code=500,
        headers={"X-Request-ID": trace},
    )
