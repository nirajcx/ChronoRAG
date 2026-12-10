"""Run with CHRONORAG_DB_TESTS=1 against a migrated PostgreSQL database."""

import hashlib
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from app.accounts import _matches, passwords
from app.auth import COOKIE, token_hash
from app.core.config import settings
from app.main import create_app
from app.tables import sessions, users
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import create_async_engine


def test_passwords_are_salted_and_verified():
    first = passwords.hash("sample")
    assert first != passwords.hash("sample")
    assert _matches("sample", first)
    assert not _matches("other", first)


@pytest.mark.skipif(os.getenv("CHRONORAG_DB_TESTS") != "1", reason="requires migrated PostgreSQL")
async def test_accounts_sessions_and_student_isolation():
    engine = create_async_engine(settings().database_url)
    ids = [uuid4(), uuid4()]
    # Use the original Phase 2 storage format for one existing account.
    salt = bytes(range(16))
    legacy = salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", b"local-test", salt, 600_000).hex()
    names = [f"test-{value}" for value in ids]
    login = "/api/v1/auth/login"
    base = "/api/v1/students"
    app = create_app()
    try:
        async with engine.begin() as conn:
            await conn.execute(
                users.insert(),
                [
                    dict(
                        id=i,
                        username=n,
                        password_hash=legacy if i == ids[0] else passwords.hash("local-test"),
                    )
                    for i, n in zip(ids, names, strict=True)
                ],
            )
        transport = httpx.ASGITransport(app)
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(transport=transport, base_url="http://test") as alice,
            httpx.AsyncClient(transport=transport, base_url="http://test") as bob,
        ):
            assert (await alice.get(base)).status_code == 401
            assert (
                await alice.post(login, json={"username": names[0], "password": "wrong"})
            ).status_code == 401
            for client, name in zip([alice, bob], names, strict=True):
                response = await client.post(
                    login, json={"username": name, "password": "local-test"}
                )
                assert response.status_code == 200
                assert "HttpOnly" in response.headers["set-cookie"]
                assert (await client.get("/api/v1/auth/me")).json()["data"]["username"] == name
            async with engine.connect() as conn:
                upgraded = await conn.scalar(
                    select(users.c.password_hash).where(users.c.id == ids[0])
                )
                assert upgraded.startswith("$argon2id$") and passwords.verify(
                    upgraded, "local-test"
                )
            assert (await alice.post(base, json={"name": "  "})).status_code == 422
            assert (
                await alice.post(base, json={"name": "Student", "owner_id": str(ids[1])})
            ).status_code == 422
            assert (
                await alice.post(
                    base, json={"name": "Student"}, headers={"Origin": "http://untrusted.invalid"}
                )
            ).status_code == 403
            created = await alice.post(base, json={"name": "  Student One  "})
            assert created.status_code == 201
            path = base + "/" + created.json()["data"]["id"]
            assert (await alice.get(path)).json()["data"]["name"] == "Student One"
            assert (await bob.get(base)).json()["data"] == []
            assert (await bob.get(path)).status_code == 404
            assert (await bob.put(path, json={"name": "Other"})).status_code == 404
            assert (await bob.delete(path)).status_code == 404
            edited = await alice.put(path, json={"name": "Updated", "institution": "College"})
            assert edited.json()["data"]["institution"] == "College"
            token = alice.cookies[COOKIE]
            async with engine.connect() as conn:
                stored = await conn.scalar(
                    select(sessions.c.token_hash).where(sessions.c.user_id == ids[0])
                )
                assert stored == token_hash(token) and stored != token
            # Fresh application, clients and connection pool read the committed record.
            fresh = create_app()
            async with (
                fresh.router.lifespan_context(fresh),
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(fresh),
                    base_url="http://test",
                    cookies={COOKIE: token},
                ) as reopened,
            ):
                assert (await reopened.get(path)).json()["data"]["name"] == "Updated"
            assert (await alice.delete(path)).json() == {"ok": True, "data": None}
            assert (await alice.get(path)).status_code == 404
            assert (await alice.post("/api/v1/auth/logout")).json() == {"ok": True, "data": None}
            assert (
                await alice.get(base, headers={"Cookie": f"{COOKIE}={token}"})
            ).status_code == 401
            async with engine.begin() as conn:
                await conn.execute(
                    update(sessions)
                    .where(sessions.c.user_id == ids[1])
                    .values(expires_at=datetime.now(UTC) - timedelta(seconds=5))
                )
            assert (await bob.get(base)).status_code == 401
    finally:
        async with engine.begin() as conn:
            await conn.execute(delete(users).where(users.c.id.in_(ids)))
        await engine.dispose()
