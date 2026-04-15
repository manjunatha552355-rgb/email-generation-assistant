"""Shared test fixtures and mock objects."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from src.config.settings import Settings
from src.core.client import GeminiClient
from src.models.schemas import TokenUsage


@pytest.fixture
def mock_settings():
    """Create mock settings without requiring a real API key."""
    return Settings(
        google_api_key="test-key-not-real",
        primary_model="gemini-3-flash-preview",
        secondary_model="gemini-3.1-flash-lite-preview",
        max_concurrent_requests=5,
        request_timeout_seconds=30,
        max_retries=3,
        max_tokens=1024,
    )


@pytest.fixture
def mock_client(mock_settings):
    """Create a mock GeminiClient that doesn't make real API calls."""
    client = GeminiClient.__new__(GeminiClient)
    client._settings = mock_settings
    client._semaphore = asyncio.Semaphore(mock_settings.max_concurrent_requests)

    async def mock_generate(system_messages, user_messages, model=None, max_tokens=None):
        return (
            "SUBJECT: Test Email Subject\n\nDear Recipient,\n\nThis is a test email body with professional content.\n\nBest regards",
            TokenUsage(input_tokens=100, output_tokens=50),
            150.0,
        )

    client.generate = AsyncMock(side_effect=mock_generate)
    client.close = AsyncMock()
    return client


@pytest.fixture
def sample_email_text():
    """Sample generated email for metric testing."""
    return (
        "SUBJECT: Follow-Up: Meeting Action Items\n\n"
        "Dear Sarah,\n\n"
        "Thank you for the meeting on Monday, April 7th. "
        "We agreed on three action items: finalize contract terms, "
        "share the updated timeline, and schedule a follow-up call. "
        "I propose we hold the follow-up call on April 14th at 2 PM EST.\n\n"
        "Best regards"
    )


@pytest.fixture
def sample_reference_email():
    """Sample reference email for comparison."""
    return (
        "SUBJECT: Follow-Up: Meeting Action Items — April 7th\n\n"
        "Dear Sarah,\n\n"
        "Thank you for taking the time to meet with us on Monday, April 7th. "
        "The following action items were agreed upon:\n"
        "1. Finalize contract terms\n"
        "2. Share updated timeline\n"
        "3. Schedule follow-up call — proposed April 14th at 2:00 PM EST\n\n"
        "Best regards"
    )


@pytest.fixture
def sample_key_facts():
    """Sample key facts for testing."""
    return [
        "Meeting was held on Monday, April 7th",
        "Three action items: finalize contract terms, share updated timeline, schedule follow-up call",
        "Follow-up call proposed for April 14th at 2 PM EST",
        "Client contact is Sarah Mitchell",
    ]
