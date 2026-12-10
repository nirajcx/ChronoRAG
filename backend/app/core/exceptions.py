import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.responses import ApiProblem, Failure, FieldIssue


def error_response(
    request: Request, status: int, problem: ApiProblem, headers=None
) -> JSONResponse:
    trace = request.state.request_id
    return JSONResponse(
        Failure(error=problem, request_id=trace).model_dump(),
        status_code=status,
        headers={**(headers or {}), "X-Request-ID": trace, "Cache-Control": "no-store"},
    )


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        status = HTTPStatus(exc.status_code)
        return error_response(
            request,
            status,
            ApiProblem(code=status.name.lower(), message=str(exc.detail)),
            exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        fields = [
            FieldIssue(field=".".join(map(str, issue["loc"])), message=issue["msg"])
            for issue in exc.errors()
        ]
        return error_response(
            request,
            422,
            ApiProblem(
                code="validation_error",
                message="Check your request fields.",
                fields=fields,
            ),
        )


def unexpected(request: Request, exc: Exception) -> JSONResponse:
    logging.getLogger("chronorag").error(
        "Unhandled %s",
        type(exc).__name__,
        extra={"request_id": request.state.request_id},
    )
    return error_response(
        request,
        500,
        ApiProblem(
            code="internal_server_error", message="An unexpected server error occurred."
        ),
    )
