"""Async database engine and session management for ProofRun.

Uses asyncpg driver with SQLAlchemy 2.0.
"""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

DEFAULT_DATABASE_URL = "postgresql+asyncpg://proofrun:proofrun_dev_pass@127.0.0.1:5432/proofrun"


def normalize_database_url(url: str | None = None) -> str:
    """Normalize database connection URL to postgresql+asyncpg."""
    target = url or os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL
    if target.startswith("postgresql://") and not target.startswith("postgresql+asyncpg://"):
        return target.replace("postgresql://", "postgresql+asyncpg://", 1)
    return target


def get_engine(database_url: str | None = None, **kwargs: Any) -> AsyncEngine:
    """Create a new async engine."""
    url = normalize_database_url(database_url)
    return create_async_engine(
        url,
        echo=kwargs.pop("echo", False),
        pool_pre_ping=kwargs.pop("pool_pre_ping", True),
        **kwargs,
    )


def get_session_factory(
    engine: AsyncEngine | None = None,
    database_url: str | None = None,
) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory."""
    active_engine = engine or get_engine(database_url)
    return async_sessionmaker(
        bind=active_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def get_db_session(
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> AsyncGenerator[AsyncSession, None]:
    """Dependency helper yielding an AsyncSession."""
    factory = session_factory or get_session_factory()
    async with factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
