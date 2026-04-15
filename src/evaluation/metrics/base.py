"""Abstract base class for evaluation metrics."""

from abc import ABC, abstractmethod
from src.core.client import GeminiClient
from src.models.schemas import EvalScore


class BaseMetric(ABC):
    """Abstract base for custom evaluation metrics.

    Each metric implements a hybrid approach:
    - Automated component (fast, cheap, deterministic)
    - LLM-as-Judge component (semantic understanding)
    - Final score is a weighted blend of both
    """

    def __init__(self, client: GeminiClient):
        self._client = client

    @property
    @abstractmethod
    def name(self) -> str:
        """Metric identifier."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of what this metric measures."""
        ...

    @abstractmethod
    async def evaluate(
        self,
        scenario_id: int,
        generated_email: str,
        reference_email: str,
        intent: str,
        key_facts: list[str],
        tone: str,
    ) -> EvalScore:
        """Evaluate a generated email against the reference.

        Args:
            scenario_id: Test scenario identifier.
            generated_email: The LLM-generated email (subject + body).
            reference_email: The human-written reference email.
            intent: Original intent input.
            key_facts: Original key facts input.
            tone: Original tone input.

        Returns:
            EvalScore with score (0.0-1.0) and reasoning.
        """
        ...

    async def _llm_judge(self, prompt: str) -> str:
        """Call the LLM as a judge with a structured evaluation prompt."""
        system = [
            {
                "type": "text",
                "text": (
                    "You are an expert email quality evaluator. "
                    "Provide precise, structured assessments. "
                    "Always respond with valid JSON."
                ),
            }
        ]
        messages = [{"role": "user", "content": prompt}]

        text, _, _ = await self._client.generate(
            system_messages=system,
            user_messages=messages,
            max_tokens=512,
        )
        return text.strip()
