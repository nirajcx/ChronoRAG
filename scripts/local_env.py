"""Create a private development environment once, preserving all existing settings."""

import os
import secrets
from pathlib import Path
from urllib.parse import quote


def initialize():
    target = Path(".env")
    if target.exists():
        return
    values = {
        "LOCAL_PASSWORD": secrets.token_urlsafe(24),
        "LANGFUSE_SECRET": secrets.token_hex(32),
        "LANGFUSE_SALT": secrets.token_hex(32),
        "LANGFUSE_ENCRYPTION_KEY": secrets.token_hex(32),
    }
    template = Path(".env.example").read_text()
    for key, value in values.items():
        template = template.replace(f"{key}=\n", f"{key}={value}\n")
    dsn = (
        "postgresql://admin:" + quote(values["LOCAL_PASSWORD"], safe="") + "@trace-db:5432/langfuse"
    )
    template = template.replace("LANGFUSE_DATABASE_URL=\n", f"LANGFUSE_DATABASE_URL={dsn}\n")
    with os.fdopen(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        file.write(template)


if __name__ == "__main__":
    initialize()
