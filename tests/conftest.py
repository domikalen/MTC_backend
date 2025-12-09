import os
import asyncio
from typing import AsyncGenerator

import pytest
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Ensure JWT secret exists for tests so core.config.Settings does not crash
os.environ.setdefault("APP_CONFIG__JWT__SECRET_KEY", "test-secret-key")

from core.db import db_helper  # noqa: E402 (import after env vars is intentional)
from core.models import Base  # noqa: E402
from httpx import AsyncClient, ASGITransport
from main import app  # noqa: E402

# Use a separate SQLite database file for tests.
TEST_DB_URL = "sqlite+aiosqlite:///./test_db.sqlite3"


@pytest.fixture(scope="session")
def event_loop():
    """
    Create a single event loop for the whole test session.

    pytest-asyncio will use this loop to run all async tests.
    """
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """
    Create a separate async engine and schema for tests.

    We do not touch the real Postgres database here.
    """
    engine = create_async_engine(TEST_DB_URL, echo=False, future=True)

    # Create all tables for all models once per test session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Point global db_helper to this engine so application code
    # (CRUD, deps, etc.) will use the test database.
    db_helper.engine = engine
    db_helper.session_factory = async_sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    yield engine

    await engine.dispose()


@pytest.fixture()
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Provide an AsyncSession bound to the test engine.

    Before each test we truncate all tables so tests do not
    interfere with each other via persisted data.
    """
    async_session = async_sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    async with async_session() as session:
        # Clean all tables before each test.
        # reversed() ensures child tables with FKs are deleted before parents.
        for table in reversed(Base.metadata.sorted_tables):
            await session.execute(table.delete())
        await session.commit()

        try:
            yield session
        finally:
            # Roll back any uncommitted transaction to keep session clean
            await session.rollback()

@pytest.fixture()
async def client(db_session, monkeypatch):
    """
    HTTP client for FastAPI app with lifespan enabled.

    - Depends on db_session so DB is cleaned before each test.
    - Patches FastAPILimiter.init so we do not need a real Redis instance.
    """

    # Patch FastAPILimiter.init in main module to a no-op.
    try:
        import main as main_module

        async def fake_init(redis_client):
            # No-op fake initializer for rate limiter
            return None

        monkeypatch.setattr(main_module.FastAPILimiter, "init", fake_init)
    except Exception:
        # If FastAPILimiter is not imported or available, ignore
        pass

    # New-style httpx usage with ASGITransport
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
