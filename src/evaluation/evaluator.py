"""Evaluation runner — orchestrates scenarios, generation, and metric scoring."""

import asyncio
import logging
from src.core.client import GeminiClient
from src.core.generator import EmailGenerator
from src.evaluation.metrics.base import BaseMetric
from src.evaluation.metrics.fact_recall import FactRecallMetric
from src.evaluation.metrics.tone_accuracy import ToneAccuracyMetric
from src.evaluation.metrics.conciseness import ConcisenessMetric
from src.evaluation.scenarios import Scenario
from src.models.schemas import EmailRequest, EvalScore, EvalReport
from src.prompts.strategies import PromptStrategy
from src.config.constants import Tone

logger = logging.getLogger(__name__)


class EvaluationRunner:
    """Runs evaluation across all scenarios and metrics for a given model/strategy."""

    def __init__(
        self,
        client: GeminiClient,
        strategy: PromptStrategy,
        model: str | None = None,
    ):
        self._client = client
        self._strategy = strategy
        self._model = model
        self._generator = EmailGenerator(client, strategy)
        self._metrics: list[BaseMetric] = [
            FactRecallMetric(client),
            ToneAccuracyMetric(client),
            ConcisenessMetric(client),
        ]

    async def run(self, scenarios: list[Scenario]) -> EvalReport:
        """Run evaluation on all scenarios.

        Args:
            scenarios: List of test scenarios.

        Returns:
            EvalReport with all scores and computed averages.
        """
        all_scores: list[EvalScore] = []

        for scenario in scenarios:
            logger.info(f"Evaluating scenario {scenario.id}: {scenario.intent[:50]}...")

            try:
                # Generate email
                request = EmailRequest(
                    intent=scenario.intent,
                    key_facts=scenario.key_facts,
                    tone=Tone(scenario.tone),
                )
                response = await self._generator.generate(
                    request, model=self._model
                )
                generated_email = f"SUBJECT: {response.subject}\n\n{response.body}"

                # Run all metrics concurrently for this scenario
                metric_tasks = [
                    metric.evaluate(
                        scenario_id=scenario.id,
                        generated_email=generated_email,
                        reference_email=scenario.reference_email,
                        intent=scenario.intent,
                        key_facts=scenario.key_facts,
                        tone=scenario.tone,
                    )
                    for metric in self._metrics
                ]
                scores = await asyncio.gather(*metric_tasks, return_exceptions=True)

                for score in scores:
                    if isinstance(score, Exception):
                        logger.error(f"Metric error for scenario {scenario.id}: {score}")
                        continue
                    all_scores.append(score)

            except Exception as e:
                logger.error(f"Failed to evaluate scenario {scenario.id}: {e}")
                continue

        report = EvalReport(
            model_id=self._model or "default",
            strategy=self._strategy.name,
            scores=all_scores,
        )
        report.compute_averages()
        return report
