"""Tests for FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.auth import create_access_token


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Create authorization headers with valid token."""
    token = create_access_token(subject="test-client")
    return {"Authorization": f"Bearer {token}"}


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "enterprise-ai-agent"


class TestTokenEndpoint:
    """Tests for OAuth2 token endpoint."""

    def test_get_token_valid_credentials(self, client):
        """Test getting token with valid credentials."""
        response = client.post(
            "/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": "enterprise-agent-client",
                "client_secret": "client-secret-12345",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data

    def test_get_token_invalid_credentials(self, client):
        """Test getting token with invalid credentials."""
        response = client.post(
            "/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": "wrong-client",
                "client_secret": "wrong-secret",
            },
        )
        assert response.status_code == 401

    def test_get_token_invalid_grant_type(self, client):
        """Test getting token with unsupported grant type."""
        response = client.post(
            "/oauth/token",
            data={
                "grant_type": "password",
                "client_id": "enterprise-agent-client",
                "client_secret": "client-secret-12345",
            },
        )
        assert response.status_code == 400


class TestProtectedEndpoints:
    """Tests for JWT-protected endpoints."""

    def test_agent_without_auth(self, client):
        """Test agent endpoint requires authentication."""
        response = client.post(
            "/api/v1/agent",
            json={"query": "reset my password"},
        )
        assert response.status_code == 403

    def test_classify_without_auth(self, client):
        """Test classify endpoint requires authentication."""
        response = client.post(
            "/api/v1/classify",
            json={"query": "reset my password"},
        )
        assert response.status_code == 403

    def test_search_without_auth(self, client):
        """Test search endpoint requires authentication."""
        response = client.post(
            "/api/v1/search",
            json={"query": "password policy"},
        )
        assert response.status_code == 403


class TestClassifyEndpoint:
    """Tests for intent classification endpoint."""

    def test_classify_password_reset(self, client, auth_headers):
        """Test classifying password reset query."""
        response = client.post(
            "/api/v1/classify",
            json={"query": "I forgot my password"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "password_reset"
        assert "confidence" in data

    def test_classify_leave_query(self, client, auth_headers):
        """Test classifying leave query."""
        response = client.post(
            "/api/v1/classify",
            json={"query": "How much vacation time do I have?"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "hr_leave_query"


class TestSearchEndpoint:
    """Tests for knowledge base search endpoint."""

    def test_search_returns_results(self, client, auth_headers):
        """Test search returns results."""
        response = client.post(
            "/api/v1/search",
            json={"query": "password reset policy"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "results" in data


class TestIntentsEndpoint:
    """Tests for intents listing endpoint."""

    def test_list_intents(self, client):
        """Test listing available intents."""
        response = client.get("/api/v1/intents")
        assert response.status_code == 200
        data = response.json()
        assert "intents" in data
        assert len(data["intents"]) == 4

        intent_names = [i["name"] for i in data["intents"]]
        assert "password_reset" in intent_names
        assert "software_request" in intent_names
        assert "hr_leave_query" in intent_names
        assert "general_help" in intent_names
