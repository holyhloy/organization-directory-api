import asyncio
import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from src.main import app
from src.models import activity
from src.models import association
from src.models import building
from src.models import organization
from src.models import phone
from src.db.base import BaseModel
from src.db.session import get_session

DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def async_engine():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def async_session(async_engine):
    """Создает новую сессию для каждого теста."""
    async_session_maker = async_sessionmaker(
        bind=async_engine, expire_on_commit=False, class_=AsyncSession
    )
    async with async_session_maker() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def async_client(async_session):
    """HTTP клиент, который использует тестовую сессию вместо боевой."""

    async def override_get_session():
        yield async_session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            follow_redirects=False,
    ) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def api_key_header():
    # Подставь сюда реальный ключ из env, если нужно - возьми из настроек
    return {"X-API-KEY": "supersecretapikey"}
