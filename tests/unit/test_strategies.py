"""Unit tests for prompt strategies."""

import pytest
from src.prompts.strategies import AdvancedStrategy, MinimalStrategy
from src.models.schemas import EmailRequest
from src.config.constants import Tone


@pytest.fixture
def sample_request():
    return EmailRequest(
        intent="Follow up after client meeting",
        key_facts=["Met on Monday", "Discussed Q3 budget"],
        tone=Tone.FORMAL,
    )


class TestAdvancedStrategy:
    """Tests for AdvancedStrategy."""

    def test_name(self):
        assert AdvancedStrategy().name == "advanced"

    def test_build_messages_structure(self, sample_request):
        strategy = AdvancedStrategy()
        system, user = strategy.build_messages(sample_request)

        assert isinstance(system, list)
        assert isinstance(user, list)
        assert len(system) == 1
        assert len(user) == 1

    def test_system_has_cache_control(self, sample_request):
        strategy = AdvancedStrategy()
        system, _ = strategy.build_messages(sample_request)
        assert "cache_control" in system[0]
        assert system[0]["cache_control"]["type"] == "ephemeral"

    def test_user_contains_intent(self, sample_request):
        strategy = AdvancedStrategy()
        _, user = strategy.build_messages(sample_request)
        assert "Follow up after client meeting" in user[0]["content"]

    def test_user_contains_facts(self, sample_request):
        strategy = AdvancedStrategy()
        _, user = strategy.build_messages(sample_request)
        content = user[0]["content"]
        assert "Met on Monday" in content
        assert "Discussed Q3 budget" in content

    def test_user_contains_tone(self, sample_request):
        strategy = AdvancedStrategy()
        _, user = strategy.build_messages(sample_request)
        assert "formal" in user[0]["content"]

    def test_user_has_cot_instruction(self, sample_request):
        strategy = AdvancedStrategy()
        _, user = strategy.build_messages(sample_request)
        content = user[0]["content"].lower()
        assert "step-by-step" in content


class TestMinimalStrategy:
    """Tests for MinimalStrategy."""

    def test_name(self):
        assert MinimalStrategy().name == "minimal"

    def test_build_messages_structure(self, sample_request):
        strategy = MinimalStrategy()
        system, user = strategy.build_messages(sample_request)
        assert len(system) == 1
        assert len(user) == 1

    def test_no_cache_control(self, sample_request):
        strategy = MinimalStrategy()
        system, _ = strategy.build_messages(sample_request)
        assert "cache_control" not in system[0]

    def test_system_is_short(self, sample_request):
        strategy = MinimalStrategy()
        system, _ = strategy.build_messages(sample_request)
        assert len(system[0]["text"]) < 500

    def test_user_contains_all_inputs(self, sample_request):
        strategy = MinimalStrategy()
        _, user = strategy.build_messages(sample_request)
        content = user[0]["content"]
        assert "Follow up after client meeting" in content
        assert "Met on Monday" in content
        assert "formal" in content
