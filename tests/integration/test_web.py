"""Integration tests for the web application."""

import json
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from src.web.app import app, _client, _settings
from src.models.schemas import TokenUsage


@pytest.fixture
def web_client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


class TestWebEndpoints:
    """Tests for web API endpoints."""

    def test_serve_frontend(self, web_client):
        resp = web_client.get("/")
        assert resp.status_code == 200
        assert "MailCraft AI" in resp.text
        assert "text/html" in resp.headers["content-type"]

    def test_get_scenarios(self, web_client):
        resp = web_client.get("/api/scenarios")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 10
        for scenario in data:
            assert "id" in scenario
            assert "intent" in scenario
            assert "key_facts" in scenario
            assert "tone" in scenario

    def test_health_check(self, web_client):
        resp = web_client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"

    def test_generate_validation_error(self, web_client):
        resp = web_client.post("/api/generate", json={
            "intent": "Hi",
            "key_facts": ["fact"],
            "tone": "formal",
        })
        assert resp.status_code == 422

    def test_generate_invalid_tone(self, web_client):
        resp = web_client.post("/api/generate", json={
            "intent": "Follow up after meeting",
            "key_facts": ["fact one"],
            "tone": "angry",
        })
        assert resp.status_code == 422

    def test_generate_empty_facts(self, web_client):
        resp = web_client.post("/api/generate", json={
            "intent": "Follow up after meeting",
            "key_facts": [],
            "tone": "formal",
        })
        assert resp.status_code == 422

    def test_emails_stats_endpoint(self, web_client):
        resp = web_client.get("/api/emails/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "by_tone" in data

    def test_emails_list_endpoint(self, web_client):
        resp = web_client.get("/api/emails")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_analytics_endpoint(self, web_client):
        resp = web_client.get("/api/analytics")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_generated" in data
        assert "by_tone" in data
        assert "avg_latency_ms" in data

    def test_compare_validation_error(self, web_client):
        resp = web_client.post("/api/compare", json={
            "intent": "Hi",
            "key_facts": ["fact"],
            "tone_a": "formal",
            "tone_b": "casual",
        })
        assert resp.status_code == 422


class TestFrontendContent:
    """Tests for frontend HTML content."""

    def test_has_form_elements(self, web_client):
        resp = web_client.get("/")
        html = resp.text
        assert 'id="intentInput"' in html
        assert 'id="factsList"' in html
        assert 'id="toneGrid"' in html
        assert 'id="generateBtn"' in html

    def test_has_output_section(self, web_client):
        resp = web_client.get("/")
        html = resp.text
        assert 'id="emailResult"' in html
        assert 'id="emailSubject"' in html
        assert 'id="emailBody"' in html

    def test_has_navigation_tabs(self, web_client):
        resp = web_client.get("/")
        html = resp.text
        assert 'data-page="compose"' in html
        assert 'data-page="compare"' in html
        assert 'data-page="library"' in html
        assert 'data-page="analytics"' in html

    def test_has_all_tones(self, web_client):
        resp = web_client.get("/")
        html = resp.text
        for tone in ["formal", "casual", "urgent", "empathetic"]:
            assert f'data-tone="{tone}"' in html

    def test_has_strategy_toggle(self, web_client):
        resp = web_client.get("/")
        html = resp.text
        assert 'data-strategy="advanced"' in html
        assert 'data-strategy="minimal"' in html

    def test_responsive_meta_tag(self, web_client):
        resp = web_client.get("/")
        assert 'viewport' in resp.text
        assert 'width=device-width' in resp.text

    def test_has_dark_mode_toggle(self, web_client):
        resp = web_client.get("/")
        assert 'toggleTheme' in resp.text
        assert 'data-theme' in resp.text

    def test_has_keyboard_shortcuts(self, web_client):
        resp = web_client.get("/")
        assert 'showShortcuts' in resp.text
