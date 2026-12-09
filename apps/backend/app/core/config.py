from functools import lru_cache

from chronorag_common.config import Settings


@lru_cache
def settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
