"""Unit tests for prompt templates."""

import pytest
from src.prompts.templates import (
    SYSTEM_PROMPT_ADVANCED,
    SYSTEM_PROMPT_MINIMAL,
    USER_PROMPT_TEMPLATE,
    USER_PROMPT_MINIMAL_TEMPLATE,
)


class TestSystemPrompts:
    """Tests for system prompt templates."""

    def test_advanced_prompt_has_role(self):
        assert "senior executive communications specialist" in SYSTEM_PROMPT_ADVANCED

    def test_advanced_prompt_has_few_shot(self):
        assert "Example 1" in SYSTEM_PROMPT_ADVANCED
        assert "Example 2" in SYSTEM_PROMPT_ADVANCED
        assert "Example 3" in SYSTEM_PROMPT_ADVANCED

    def test_advanced_prompt_has_tone_guidelines(self):
        assert "Formal" in SYSTEM_PROMPT_ADVANCED
        assert "Casual" in SYSTEM_PROMPT_ADVANCED
        assert "Urgent" in SYSTEM_PROMPT_ADVANCED
        assert "Empathetic" in SYSTEM_PROMPT_ADVANCED

    def test_advanced_prompt_has_output_format(self):
        assert "SUBJECT:" in SYSTEM_PROMPT_ADVANCED

    def test_minimal_prompt_is_short(self):
        assert len(SYSTEM_PROMPT_MINIMAL) < len(SYSTEM_PROMPT_ADVANCED)
        assert len(SYSTEM_PROMPT_MINIMAL) < 500

    def test_minimal_prompt_has_format(self):
        assert "SUBJECT:" in SYSTEM_PROMPT_MINIMAL


class TestUserPromptTemplates:
    """Tests for user prompt formatting."""

    def test_advanced_template_formatting(self):
        result = USER_PROMPT_TEMPLATE.format(
            intent="Follow up after meeting",
            facts_formatted="- Met on Monday\n- Discussed budget",
            tone="formal",
        )
        assert "Follow up after meeting" in result
        assert "Met on Monday" in result
        assert "formal" in result
        assert "step-by-step" in result.lower()

    def test_minimal_template_formatting(self):
        result = USER_PROMPT_MINIMAL_TEMPLATE.format(
            intent="Follow up after meeting",
            facts_formatted="- Met on Monday",
            tone="formal",
        )
        assert "Follow up after meeting" in result
        assert "Met on Monday" in result
