from importlib.metadata import version
from typing import Annotated

import httpx
from app import auth, students
from app.api.dependencies import services
from app.core.responses import ApiProblem, Failure, Success
from app.services.connectivity import Services, ServiceStatus
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

api = APIRouter(prefix="/api/v1")
api.include_router(auth.router)
api.include_router(students.router)
health = APIRouter(prefix="/health")
Runtime = Annotated[Services, Depends(services)]


@health.get("/live")
async def live() -> Success[dict[str, str]]:
    return Success(data={"status": "alive"})


class Readiness(BaseModel):
    ready: bool
    services: list[ServiceStatus]


class Unready(Failure):
    data: Readiness


@health.get("/ready", response_model=Success[Readiness], responses={503: {"model": Unready}})
async def ready(runtime: Runtime, request: Request):
    states = await runtime.status()
    available = all(s.available for s in states if s.required)
    data = Readiness(ready=available, services=states)
    if not available:
        failure = Unready(
            data=data,
            request_id=request.state.request_id,
            error=ApiProblem(
                code="service_unavailable", message="Required services are unavailable."
            ),
        )
        return JSONResponse(failure.model_dump(), status_code=503)
    return Success(data=data)


@api.get("/system/status")
async def status(runtime: Runtime) -> Success[list[ServiceStatus]]:
    return Success(data=await runtime.status())


@api.get("/system/version")
async def release() -> Success[dict[str, str]]:
    return Success(data={"version": version("chronorag-backend")})


@api.get("/models")
async def models(runtime: Runtime) -> Success[dict[str, list[str]]]:
    try:
        return Success(data={"models": await runtime.ollama.models()})
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Ollama model catalog unavailable") from exc
