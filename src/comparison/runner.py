"""Comparison runner — runs evaluation across two models/strategies."""

import logging
from src.core.client import GeminiClient
from src.evaluation.evaluator import EvaluationRunner
from src.evaluation.scenarios import Scenario
from src.models.schemas import EvalReport
from src.prompts.strategies import PromptStrategy

logger = logging.getLogger(__name__)


class ComparisonRunner:
    """Runs the same evaluation scenarios against two different model/strategy combinations."""

    def __init__(self, client: GeminiClient):
        self._client = client

    async def run(
        self,
        scenarios: list[Scenario],
        strategy_a: PromptStrategy,
        strategy_b: PromptStrategy,
        model_a: str,
        model_b: str | None = None,
    ) -> tuple[EvalReport, EvalReport]:
        """Run evaluation for both configurations.

        Args:
            scenarios: Test scenarios.
            strategy_a: First prompt strategy (e.g., AdvancedStrategy).
            strategy_b: Second prompt strategy (e.g., MinimalStrategy).
            model_a: Model for first configuration.
            model_b: Model for second configuration (defaults to model_a).

        Returns:
            Tuple of (report_a, report_b).
        """
        model_b = model_b or model_a

        logger.info(f"Running evaluation: {model_a}/{strategy_a.name}")
        runner_a = EvaluationRunner(self._client, strategy_a, model_a)
        report_a = await runner_a.run(scenarios)

        logger.info(f"Running evaluation: {model_b}/{strategy_b.name}")
        runner_b = EvaluationRunner(self._client, strategy_b, model_b)
        report_b = await runner_b.run(scenarios)

        return report_a, report_b
