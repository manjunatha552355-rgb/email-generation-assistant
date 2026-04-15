"""Integration tests for model comparison pipeline."""

import asyncio
import pytest
import json
from unittest.mock import AsyncMock
from src.core.client import GeminiClient
from src.comparison.runner import ComparisonRunner
from src.comparison.analyzer import ComparisonAnalyzer
from src.evaluation.scenarios import Scenario
from src.prompts.strategies import AdvancedStrategy, MinimalStrategy
from src.models.schemas import TokenUsage, EvalReport, EvalScore


@pytest.fixture
def mock_comparison_client(mock_settings):
    """Client for comparison tests."""
    client = GeminiClient.__new__(GeminiClient)
    client._settings = mock_settings
    client._semaphore = asyncio.Semaphore(5)

    async def generate(system_messages, user_messages, model=None, max_tokens=None):
        system_text = system_messages[0]["text"] if system_messages else ""
        user_text = user_messages[0]["content"] if user_messages else ""

        if "evaluate" in user_text.lower()[:100] or "evaluator" in system_text.lower():
            if "fact" in user_text.lower():
                resp = json.dumps({
                    "assessments": [{"fact_number": 1, "status": "present", "explanation": "ok"}],
                    "overall_reasoning": "ok",
                })
            elif "tone" in user_text.lower():
                resp = json.dumps({"rating": 4, "tone_markers_correct": [], "tone_markers_incorrect": [], "reasoning": "ok"})
            else:
                resp = json.dumps({"rating": 4, "unnecessary_phrases": [], "clarity_issues": [], "reasoning": "ok"})
        else:
            resp = "SUBJECT: Test Email\n\nDear Team,\n\nThis is a test.\n\nBest regards"

        return resp, TokenUsage(input_tokens=100, output_tokens=50), 150.0

    client.generate = AsyncMock(side_effect=generate)
    client.close = AsyncMock()
    return client


class TestComparisonRunner:
    """Tests for comparison runner."""

    @pytest.mark.asyncio
    async def test_run_comparison(self, mock_comparison_client):
        scenarios = [
            Scenario(id=1, intent="Test intent", key_facts=["Fact 1"], tone="formal",
                     reference_subject="Test", reference_body="Body"),
        ]

        runner = ComparisonRunner(mock_comparison_client)
        report_a, report_b = await runner.run(
            scenarios,
            strategy_a=AdvancedStrategy(),
            strategy_b=MinimalStrategy(),
            model_a="model-a",
            model_b="model-b",
        )

        assert report_a.strategy == "advanced"
        assert report_b.strategy == "minimal"
        assert report_a.model_id == "model-a"
        assert report_b.model_id == "model-b"


class TestComparisonAnalyzer:
    """Tests for comparison analysis."""

    def test_analyze_clear_winner(self):
        report_a = EvalReport(
            model_id="model-a", strategy="advanced",
            scores=[
                EvalScore(scenario_id=1, metric_name="fact_recall", score=0.9, reasoning="good"),
                EvalScore(scenario_id=1, metric_name="tone_accuracy", score=0.85, reasoning="good"),
            ],
        )
        report_b = EvalReport(
            model_id="model-b", strategy="minimal",
            scores=[
                EvalScore(scenario_id=1, metric_name="fact_recall", score=0.6, reasoning="ok"),
                EvalScore(scenario_id=1, metric_name="tone_accuracy", score=0.5, reasoning="ok"),
            ],
        )

        analyzer = ComparisonAnalyzer()
        analysis = analyzer.analyze(report_a, report_b)

        assert "model-a" in analysis["overall_winner"]
        assert analysis["config_a"]["overall_score"] > analysis["config_b"]["overall_score"]
        assert analysis["recommendation"]
        assert analysis["biggest_failure_mode"]

    def test_analyze_tie(self):
        report_a = EvalReport(
            model_id="model-a", strategy="advanced",
            scores=[EvalScore(scenario_id=1, metric_name="m1", score=0.8, reasoning="")],
        )
        report_b = EvalReport(
            model_id="model-b", strategy="minimal",
            scores=[EvalScore(scenario_id=1, metric_name="m1", score=0.8, reasoning="")],
        )

        analyzer = ComparisonAnalyzer()
        analysis = analyzer.analyze(report_a, report_b)
        assert "tie" in analysis["overall_winner"].lower()

    def test_generate_report(self):
        report_a = EvalReport(
            model_id="model-a", strategy="advanced",
            scores=[EvalScore(scenario_id=1, metric_name="fact_recall", score=0.9, reasoning="good")],
        )
        report_b = EvalReport(
            model_id="model-b", strategy="minimal",
            scores=[EvalScore(scenario_id=1, metric_name="fact_recall", score=0.6, reasoning="ok")],
        )

        analyzer = ComparisonAnalyzer()
        analysis = analyzer.analyze(report_a, report_b)
        markdown = analyzer.generate_report(analysis)

        assert "# Model Comparison Analysis" in markdown
        assert "fact_recall" in markdown
        assert "Winner" in markdown
        assert "Recommendation" in markdown
