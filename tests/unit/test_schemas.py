"""Unit tests for Pydantic data models."""

import pytest
from pydantic import ValidationError
from src.models.schemas import EmailRequest, EmailResponse, EvalScore, EvalReport, TokenUsage
from src.config.constants import Tone


class TestEmailRequest:
    """Tests for EmailRequest validation."""

    def test_valid_request(self):
        req = EmailRequest(
            intent="Follow up after meeting",
            key_facts=["Met on Monday", "Discussed budget"],
            tone=Tone.FORMAL,
        )
        assert req.intent == "Follow up after meeting"
        assert len(req.key_facts) == 2
        assert req.tone == Tone.FORMAL

    def test_intent_too_short(self):
        with pytest.raises(ValidationError):
            EmailRequest(intent="Hi", key_facts=["fact"], tone=Tone.CASUAL)

    def test_intent_stripped(self):
        req = EmailRequest(
            intent="   Follow up after meeting   ",
            key_facts=["fact one"],
            tone=Tone.FORMAL,
        )
        assert req.intent == "Follow up after meeting"

    def test_empty_facts_rejected(self):
        with pytest.raises(ValidationError):
            EmailRequest(intent="Follow up meeting", key_facts=[], tone=Tone.FORMAL)

    def test_whitespace_only_facts_rejected(self):
        with pytest.raises(ValidationError):
            EmailRequest(
                intent="Follow up meeting",
                key_facts=["   ", "  "],
                tone=Tone.FORMAL,
            )

    def test_facts_stripped(self):
        req = EmailRequest(
            intent="Follow up meeting",
            key_facts=["  fact one  ", " fact two "],
            tone=Tone.CASUAL,
        )
        assert req.key_facts == ["fact one", "fact two"]

    def test_fact_too_long(self):
        with pytest.raises(ValidationError):
            EmailRequest(
                intent="Follow up meeting",
                key_facts=["x" * 301],
                tone=Tone.FORMAL,
            )

    def test_all_tones_valid(self):
        for tone in Tone:
            req = EmailRequest(
                intent="Test email purpose",
                key_facts=["fact"],
                tone=tone,
            )
            assert req.tone == tone

    def test_invalid_tone(self):
        with pytest.raises(ValidationError):
            EmailRequest(
                intent="Follow up meeting",
                key_facts=["fact"],
                tone="angry",
            )


class TestTokenUsage:
    """Tests for TokenUsage model."""

    def test_defaults(self):
        usage = TokenUsage()
        assert usage.input_tokens == 0
        assert usage.output_tokens == 0
        assert usage.total_tokens == 0

    def test_total_tokens(self):
        usage = TokenUsage(input_tokens=100, output_tokens=50)
        assert usage.total_tokens == 150

    def test_cache_fields(self):
        usage = TokenUsage(
            input_tokens=100,
            output_tokens=50,
            cache_creation_input_tokens=80,
            cache_read_input_tokens=20,
        )
        assert usage.cache_creation_input_tokens == 80
        assert usage.cache_read_input_tokens == 20


class TestEmailResponse:
    """Tests for EmailResponse model."""

    def test_valid_response(self):
        resp = EmailResponse(
            subject="Test Subject",
            body="Test body content",
            model_used="claude-sonnet-4-20250514",
            strategy_used="advanced",
            latency_ms=150.5,
        )
        assert resp.subject == "Test Subject"
        assert resp.latency_ms == 150.5

    def test_negative_latency_rejected(self):
        with pytest.raises(ValidationError):
            EmailResponse(
                subject="Test",
                body="Body",
                model_used="model",
                strategy_used="strat",
                latency_ms=-1.0,
            )


class TestEvalScore:
    """Tests for EvalScore model."""

    def test_valid_score(self):
        score = EvalScore(
            scenario_id=1,
            metric_name="fact_recall",
            score=0.85,
            reasoning="Good fact coverage",
        )
        assert score.score == 0.85

    def test_score_out_of_range(self):
        with pytest.raises(ValidationError):
            EvalScore(scenario_id=1, metric_name="test", score=1.5)

        with pytest.raises(ValidationError):
            EvalScore(scenario_id=1, metric_name="test", score=-0.1)


class TestEvalReport:
    """Tests for EvalReport model."""

    def test_compute_averages(self):
        report = EvalReport(
            model_id="test-model",
            strategy="advanced",
            scores=[
                EvalScore(scenario_id=1, metric_name="fact_recall", score=0.8),
                EvalScore(scenario_id=2, metric_name="fact_recall", score=0.9),
                EvalScore(scenario_id=1, metric_name="tone_accuracy", score=0.7),
                EvalScore(scenario_id=2, metric_name="tone_accuracy", score=0.6),
            ],
        )
        report.compute_averages()
        assert report.averages["fact_recall"] == pytest.approx(0.85)
        assert report.averages["tone_accuracy"] == pytest.approx(0.65)

    def test_overall_average(self):
        report = EvalReport(
            model_id="test",
            strategy="minimal",
            scores=[
                EvalScore(scenario_id=1, metric_name="m1", score=0.8),
                EvalScore(scenario_id=1, metric_name="m2", score=0.6),
            ],
        )
        report.compute_averages()
        assert report.overall_average == pytest.approx(0.7)
