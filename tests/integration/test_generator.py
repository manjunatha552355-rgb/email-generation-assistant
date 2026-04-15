"""Integration tests for the email generation pipeline."""

import asyncio
import pytest
from unittest.mock import AsyncMock
from src.core.client import GeminiClient
from src.core.generator import EmailGenerator
from src.models.schemas import EmailRequest, TokenUsage
from src.prompts.strategies import AdvancedStrategy, MinimalStrategy
from src.config.constants import Tone


@pytest.fixture
def mock_api_client(mock_settings):
    """Client with mocked API that returns realistic email responses."""
    client = GeminiClient.__new__(GeminiClient)
    client._settings = mock_settings
    client._semaphore = asyncio.Semaphore(5)

    async def realistic_generate(system_messages, user_messages, model=None, max_tokens=None):
        # Check if user message contains "formal"
        user_content = user_messages[0]["content"] if user_messages else ""

        if "urgent" in user_content.lower():
            response = (
                "SUBJECT: URGENT: Action Required Immediately\n\n"
                "Team,\n\n"
                "This requires immediate attention. The deadline is tomorrow.\n\n"
                "Please act now.\n\n"
                "Regards"
            )
        elif "casual" in user_content.lower():
            response = (
                "SUBJECT: Quick update!\n\n"
                "Hey!\n\n"
                "Just wanted to share a quick update. Everything's going great!\n\n"
                "Cheers"
            )
        else:
            response = (
                "SUBJECT: Follow-Up: Meeting Discussion\n\n"
                "Dear Team,\n\n"
                "Thank you for your time. I am writing to follow up on our recent discussion.\n\n"
                "Best regards"
            )

        return response, TokenUsage(input_tokens=200, output_tokens=100), 250.0

    client.generate = AsyncMock(side_effect=realistic_generate)
    client.close = AsyncMock()
    return client


class TestEmailGeneratorIntegration:
    """End-to-end tests for email generation with mocked API."""

    @pytest.mark.asyncio
    async def test_formal_email_generation(self, mock_api_client):
        generator = EmailGenerator(mock_api_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Follow up after client meeting",
            key_facts=["Met on Monday", "Discussed budget"],
            tone=Tone.FORMAL,
        )
        response = await generator.generate(request)

        assert response.subject
        assert response.body
        assert response.strategy_used == "advanced"
        assert response.latency_ms > 0
        assert response.token_usage.total_tokens > 0

    @pytest.mark.asyncio
    async def test_casual_email_generation(self, mock_api_client):
        generator = EmailGenerator(mock_api_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Share a quick update with the team",
            key_facts=["Project is on track"],
            tone=Tone.CASUAL,
        )
        response = await generator.generate(request)
        assert response.subject
        assert response.body

    @pytest.mark.asyncio
    async def test_urgent_email_generation(self, mock_api_client):
        generator = EmailGenerator(mock_api_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Notify team about urgent server outage",
            key_facts=["Server down since 3PM", "All transactions affected"],
            tone=Tone.URGENT,
        )
        response = await generator.generate(request)
        assert response.subject
        assert "URGENT" in response.subject.upper() or "ACTION" in response.subject.upper()

    @pytest.mark.asyncio
    async def test_minimal_strategy(self, mock_api_client):
        generator = EmailGenerator(mock_api_client, MinimalStrategy())
        request = EmailRequest(
            intent="Follow up after meeting",
            key_facts=["Met Monday"],
            tone=Tone.FORMAL,
        )
        response = await generator.generate(request)
        assert response.strategy_used == "minimal"

    @pytest.mark.asyncio
    async def test_model_override(self, mock_api_client):
        generator = EmailGenerator(mock_api_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Follow up after meeting",
            key_facts=["Met Monday"],
            tone=Tone.FORMAL,
        )
        response = await generator.generate(request, model="claude-haiku-4-5-20251001")
        assert response.model_used == "claude-haiku-4-5-20251001"

    @pytest.mark.asyncio
    async def test_response_parsing_subject_body(self, mock_api_client):
        generator = EmailGenerator(mock_api_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Follow up on meeting discussion",
            key_facts=["Discussed roadmap"],
            tone=Tone.FORMAL,
        )
        response = await generator.generate(request)

        # Subject should not contain "SUBJECT:" prefix
        assert not response.subject.startswith("SUBJECT:")
        # Body should not be empty
        assert len(response.body) > 10


class TestResponseParsing:
    """Tests for the _parse_response static method."""

    def test_standard_format(self):
        text = "SUBJECT: Test Subject\n\nDear Team,\n\nThis is the body."
        subject, body = EmailGenerator._parse_response(text)
        assert subject == "Test Subject"
        assert "Dear Team" in body

    def test_lowercase_subject(self):
        text = "subject: Test Subject\n\nBody here."
        subject, body = EmailGenerator._parse_response(text)
        assert subject == "Test Subject"

    def test_no_subject_prefix(self):
        text = "Important Email Title\n\nBody paragraph here."
        subject, body = EmailGenerator._parse_response(text)
        assert subject == "Important Email Title"
        assert "Body paragraph" in body

    def test_empty_body(self):
        text = "SUBJECT: Just a subject"
        subject, body = EmailGenerator._parse_response(text)
        assert subject
