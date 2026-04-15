"""Prompt strategy implementations using advanced prompt engineering techniques."""

from abc import ABC, abstractmethod
from src.models.schemas import EmailRequest
from src.prompts.templates import (
    SYSTEM_PROMPT_ADVANCED,
    SYSTEM_PROMPT_MINIMAL,
    USER_PROMPT_TEMPLATE,
    USER_PROMPT_MINIMAL_TEMPLATE,
)


class PromptStrategy(ABC):
    """Abstract base for prompt strategies."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Strategy identifier."""
        ...

    @abstractmethod
    def build_messages(self, request: EmailRequest) -> tuple[list[dict], list[dict]]:
        """Build system and user messages for the API call.

        Returns (system_messages, user_messages).
        """
        ...

    def _format_facts(self, facts: list[str]) -> str:
        return "\n".join(f"- {fact}" for fact in facts)


class AdvancedStrategy(PromptStrategy):
    """Advanced strategy combining Role-Playing, Few-Shot Examples, and Chain-of-Thought.

    Techniques used:
    1. Role-Playing: LLM assumes the persona of a senior communications specialist
    2. Few-Shot: 3 curated examples (formal, casual, urgent) demonstrate expected output
    3. Chain-of-Thought: User prompt instructs model to analyze before composing

    The system prompt uses cache_control for cost efficiency since it's large and
    repeated across requests.
    """

    @property
    def name(self) -> str:
        return "advanced"

    def build_messages(self, request: EmailRequest) -> tuple[list[dict], list[dict]]:
        system_messages = [
            {
                "type": "text",
                "text": SYSTEM_PROMPT_ADVANCED,
                "cache_control": {"type": "ephemeral"},
            }
        ]

        facts_formatted = self._format_facts(request.key_facts)
        user_text = USER_PROMPT_TEMPLATE.format(
            intent=request.intent,
            facts_formatted=facts_formatted,
            tone=request.tone.value,
        )

        user_messages = [{"role": "user", "content": user_text}]

        return system_messages, user_messages


class MinimalStrategy(PromptStrategy):
    """Minimal baseline strategy for comparison — simple zero-shot prompt.

    No role-playing, no few-shot examples, no chain-of-thought.
    Used as the control group in model/strategy comparison.
    """

    @property
    def name(self) -> str:
        return "minimal"

    def build_messages(self, request: EmailRequest) -> tuple[list[dict], list[dict]]:
        system_messages = [
            {
                "type": "text",
                "text": SYSTEM_PROMPT_MINIMAL,
            }
        ]

        facts_formatted = self._format_facts(request.key_facts)
        user_text = USER_PROMPT_MINIMAL_TEMPLATE.format(
            intent=request.intent,
            facts_formatted=facts_formatted,
            tone=request.tone.value,
        )

        user_messages = [{"role": "user", "content": user_text}]

        return system_messages, user_messages
