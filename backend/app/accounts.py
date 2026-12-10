"""Account credentials and first-run provisioning."""

import asyncio
import hashlib
import hmac
import secrets
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import settings
from app.tables import User

passwords = PasswordHasher()
# Unknown usernames still take a password verification step.
_dummy_hash = passwords.hash(secrets.token_urlsafe(32))


def _matches(password: str, stored: str) -> bool:
    if stored.startswith("$argon2"):
        try:
            return passwords.verify(stored, password)
        except (VerificationError, InvalidHashError):
            return False
    # Accounts created before Argon2 used a hex salt and a PBKDF2 digest.
    try:
        salt, digest = stored.split(":")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
        return hmac.compare_digest(candidate, bytes.fromhex(digest))
    except ValueError:
        return False


async def authenticate(db: AsyncSession, username: str, password: str) -> User | None:
    user = await db.scalar(select(User).where(User.username == username))
    stored = user.password_hash if user else _dummy_hash
    valid = await asyncio.to_thread(_matches, password, stored)
    if not valid or user is None:
        return None
    if not stored.startswith("$argon2") or passwords.check_needs_rehash(stored):
        user.password_hash = await asyncio.to_thread(passwords.hash, password)
    return user


async def bootstrap():
    config = settings()
    engine = create_async_engine(config.database_url)
    try:
        async with engine.begin() as conn:
            if await conn.scalar(select(User.id).where(User.username == config.local_user)):
                return
            await conn.execute(
                insert(User)
                .values(
                    id=uuid4(),
                    username=config.local_user,
                    password_hash=passwords.hash(config.local_password.get_secret_value()),
                )
                .on_conflict_do_nothing(index_elements=[User.username])
            )
    finally:
        await engine.dispose()
