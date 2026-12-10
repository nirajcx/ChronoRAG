from collections.abc import AsyncIterator

from app.services.connectivity import Services
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession


def services(request: Request) -> Services:
    return request.app.state.services


async def session(request: Request) -> AsyncIterator[AsyncSession]:
    async with AsyncSession(services(request).engine) as db:
        yield db
