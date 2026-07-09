import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "SIGNVERSE"


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "services" in data


@pytest.mark.asyncio
async def test_generate_sentence(client):
    response = await client.post(
        "/api/v1/sentences/generate",
        json={"words": ["I", "WATER", "NEED"], "language": "en"},
    )
    assert response.status_code in (200, 503)


@pytest.mark.asyncio
async def test_emergency_gestures(client):
    response = await client.get("/api/v1/emergency/gestures")
    assert response.status_code == 200
    gestures = response.json()
    assert len(gestures) >= 3


@pytest.mark.asyncio
async def test_settings(client):
    response = await client.get("/api/v1/settings")
    assert response.status_code == 200
    data = response.json()
    assert "default_language" in data


@pytest.mark.asyncio
async def test_voice_to_sign(client):
    response = await client.post(
        "/api/v1/voice-to-sign/convert",
        json={"text": "I need water", "source_language": "en"},
    )
    assert response.status_code in (200, 503)
    if response.status_code == 200:
        data = response.json()
        assert "glosses" in data
        assert "signs" in data
