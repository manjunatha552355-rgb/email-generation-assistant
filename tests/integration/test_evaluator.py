"""Integration tests for the evaluation pipeline."""

import asyncio
import pytest
import json
from unittest.mock import AsyncMock
from src.core.client import GeminiClient
from src.evaluation.evaluator import EvaluationRunner
from src.evaluation.scenarios import Scenario, load_scenarios
from src.prompts.strategies import AdvancedStrategy
from src.models.schemas import TokenUsage


@pytest.fixture
def mock_eval_client(mock_settings):
    """Client that returns appropriate responses for both generation and evaluation."""
    client = GeminiClient.__new__(GeminiClient)
    client._settings = mock_settings
    client._semaphore = asyncio.Semaphore(5)

    call_count = 0

    async def multi_purpose_generate(system_messages, user_messages, model=None, max_tokens=None):
        nonlocal call_count
        call_count += 1

        system_text = system_messages[0]["text"] if system_messages else ""
        user_text = user_messages[0]["content"] if user_messages else ""

        # If it's an evaluation call (LLM-as-judge)
        if "evaluator" in system_text.lower() or "evaluate" in user_text.lower()[:100]:
            if "fact" in user_text.lower():
                response = json.dumps({
                    "assessments": [
                        {"fact_number": 1, "status": "present", "explanation": "Found"},
                        {"fact_number": 2, "status": "present", "explanation": "Found"},
                    ],
                    "overall_reasoning": "All facts present",
                })
            elif "tone" in user_text.lower():
                response = json.dumps({
                    "rating": 4,
                    "tone_markers_correct": ["professional greeting"],
                    "tone_markers_incorrect": [],
                    "reasoning": "Good tone match",
                })
            else:
                response = json.dumps({
                    "rating": 4,
                    "unnecessary_phrases": [],
                    "clarity_issues": [],
                    "reasoning": "Clear and concise",
                })
        else:
            # It's a generation call
            response = (
                "SUBJECT: Follow-Up: Meeting Action Items\n\n"
                "Dear Sarah,\n\n"
                "Thank you for the meeting on Monday, April 7th. "
                "We agreed on three action items: finalize contract terms, "
                "share timeline, and schedule follow-up call on April 14th at 2 PM EST.\n\n"
                "Best regards"
            )

        return response, TokenUsage(input_tokens=150, output_tokens=80), 200.0

    client.generate = AsyncMock(side_effect=multi_purpose_generate)
    client.close = AsyncMock()
    return client


class TestEvaluationRunnerIntegration:
    """End-to-end evaluation pipeline tests."""

    @pytest.mark.asyncio
    async def test_run_single_scenario(self, mock_eval_client):
        scenario = Scenario(
            id=1,
            intent="Follow up after meeting",
            key_facts=["Met on Monday", "Discussed budget"],
            tone="formal",
            reference_subject="Follow-Up",
            reference_body="Dear Team, Thank you for the meeting.",
        )

        runner = EvaluationRunner(mock_eval_client, AdvancedStrategy(), "test-model")
        report = await runner.run([scenario])

        assert report.model_id == "test-model"
        assert report.strategy == "advanced"
        assert len(report.scores) == 3  # 3 metrics
        assert all(0.0 <= s.score <= 1.0 for s in report.scores)

    @pytest.mark.asyncio
    async def test_run_multiple_scenarios(self, mock_eval_client):
        scenarios = [
            Scenario(
                id=i,
                intent=f"Test intent {i}",
                key_facts=[f"Fact {i}"],
                tone="formal",
                reference_subject=f"Subject {i}",
                reference_body=f"Body {i}",
            )
            for i in range(1, 4)
        ]

        runner = EvaluationRunner(mock_eval_client, AdvancedStrategy(), "test-model")
        report = await runner.run(scenarios)

        assert len(report.scores) == 9  # 3 scenarios * 3 metrics
        report.compute_averages()
        assert len(report.averages) == 3

    @pytest.mark.asyncio
    async def test_report_averages_computed(self, mock_eval_client):
        scenario = Scenario(
            id=1,
            intent="Follow up meeting",
            key_facts=["Met Monday"],
            tone="formal",
            reference_subject="Follow-Up",
            reference_body="Body text",
        )

        runner = EvaluationRunner(mock_eval_client, AdvancedStrategy(), "test-model")
        report = await runner.run([scenario])

        assert report.averages  # Should be computed
        assert report.overall_average > 0


class TestScenarioLoader:
    """Tests for scenario loading."""

    def test_load_scenarios(self):
        scenarios = load_scenarios()
        assert len(scenarios) == 10
        for s in scenarios:
            assert s.id >= 1
            assert s.intent
            assert s.key_facts
            assert s.tone in ("formal", "casual", "urgent", "empathetic")
            assert s.reference_subject
            assert s.reference_body

    def test_scenario_reference_email(self):
        scenarios = load_scenarios()
        for s in scenarios:
            ref = s.reference_email
            assert "SUBJECT:" in ref
            assert len(ref) > 50
