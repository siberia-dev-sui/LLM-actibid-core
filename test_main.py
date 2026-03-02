import pytest
from fastapi.testclient import TestClient
from main import app
from dependencies import get_redis_client, get_qdrant_client

class MockRedis:
    async def xadd(self, name, fields):
        self.last_stream = name
        self.last_fields = fields
        return "12345-0"
    
    async def aclose(self):
        pass

class MockQdrant:
    async def close(self):
        pass

async def override_get_redis_client():
    yield MockRedis()

async def override_get_qdrant_client():
    yield MockQdrant()

# Dependency Injection Overrides for Testing Mode
app.dependency_overrides[get_redis_client] = override_get_redis_client
app.dependency_overrides[get_qdrant_client] = override_get_qdrant_client

client = TestClient(app)

def test_push_search_query_success():
    payload = {
        "query": "Fetch highest BTC bids and evaluate risk",
        "agent_id": "jarvis_alpha_01"
    }
    response = client.post("/api/v1/mcp/execute", json=payload)
    
    assert response.status_code == 202
    assert response.json()["status"] == "accepted"
    assert "x-request-id" in response.headers

def test_push_search_query_validation_error():
    payload = {
        "query": "a", # Exprofeso demasiado corto (min_length=2)
        "agent_id": "jarvis_alpha_01"
    }
    response = client.post("/api/v1/mcp/execute", json=payload)
    
    assert response.status_code == 422
