"""测试 API 接口"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.config import settings

API_HEADERS = {"X-API-Key": settings.API_KEY}


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_root(client):
    resp = await client.get("/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_locations_no_auth(client):
    """未认证应该被拒绝"""
    resp = await client.get("/api/v1/locations")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_locations_with_auth(client):
    """认证后能获取分馆列表"""
    resp = await client.get("/api/v1/locations", headers=API_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    if data:
        assert "name" in data[0]
        assert "address" in data[0]


@pytest.mark.asyncio
async def test_conversations_empty(client):
    """空数据时不报错"""
    resp = await client.get("/api/v1/conversations", headers=API_HEADERS)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200