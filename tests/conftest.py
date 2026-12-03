import os
from pathlib import Path

# Configure an isolated database BEFORE any backend module is imported.
TEST_DB = Path(__file__).resolve().parent / "test_smartshop.db"
TEST_DB.unlink(missing_ok=True)
os.environ.update(
    {
        "DATABASE_URL": f"sqlite+aiosqlite:///{TEST_DB}",
        "ENVIRONMENT": "test",
        "DEBUG": "true",
        "SECRET_KEY": "test-secret-key-with-at-least-32-characters-long",
        "ADMIN_EMAIL": "admin@test.local",
        "ADMIN_PASSWORD": "TestPass123!",
        "ADMIN_NAME": "Test Administrator",
        "ABA_ENABLED": "false",
        "BOT_ENABLED": "false",
        "REDIS_ENABLED": "false",
        "ADMIN_TELEGRAM_IDS": "",
        "PUBLIC_BASE_URL": "http://test",
    }
)

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from backend.db import engine  # noqa: E402
from backend.main import app  # noqa: E402
from database.seeders.seed import seed  # noqa: E402


@pytest_asyncio.fixture(scope="session", autouse=True)
async def prepared_db():
    await seed(reset=True)
    yield
    await engine.dispose()
    TEST_DB.unlink(missing_ok=True)


@pytest_asyncio.fixture(scope="session")
async def client(prepared_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture(scope="session")
async def admin_token(client):
    response = await client.post(
        "/api/auth/login",
        json={"email": "admin@test.local", "password": "TestPass123!"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def auth(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}
