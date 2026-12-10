from importlib.metadata import version
from typing import Annotated

import httpx
from app.api.dependencies import services
from app.services.connectivity import Services, ServiceStatus
from fastapi import APIRouter, Depends, HTTPException, Response

api = APIRouter(prefix="/api/v1")
health = APIRouter(prefix="/health")
Runtime = Annotated[Services, Depends(services)]


@health.get("/live")
async def live():
    return {"status": "alive"}


@health.get("/ready")
async def ready(runtime: Runtime, response: Response):
    states = await runtime.status()
    available = all(s.available for s in states if s.required)
    response.status_code = 200 if available else 503
    return {"ready": available, "services": states}


@api.get("/system/status")
async def status(runtime: Runtime) -> list[ServiceStatus]:
    return await runtime.status()


@api.get("/system/version")
async def release():
    return {"version": version("chronorag-backend")}


@api.get("/models")
async def models(runtime: Runtime):
    try:
        return {"models": await runtime.ollama.models()}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Ollama model catalog unavailable") from exc
