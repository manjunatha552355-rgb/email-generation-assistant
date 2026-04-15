"""Unit tests for evaluation metrics — automated components only."""

import pytest
from unittest.mock import AsyncMock
from src.evaluation.metrics.fact_recall import FactRecallMetric
from src.evaluation.metrics.tone_accuracy import ToneAccuracyMetric
from src.evaluation.metrics.conciseness import ConcisenessMetric


@pytest.fixture
def mock_llm_client():
    """Create a mock client for metrics that bypasses LLM calls."""
    client = AsyncMock()
    client.generate = AsyncMock(return_value=(
        '{"assessments": [{"fact_number": 1, "status": "present", "explanation": "found"}], "overall_reasoning": "test"}',
        None,
        100.0,
    ))
    return client


class TestFactRecallAutomated:
    """Tests for fact recall automated scoring (token overlap)."""

    def test_all_facts_present(self, mock_llm_client):
        metric = FactRecallMetric(mock_llm_client)
        email = "Meeting was held on Monday April 7th. We discussed the budget overrun of 12 percent."
        facts = ["Meeting was held on Monday", "budget overrun of 12 percent"]
        score = metric._automated_score(email, facts)
        assert score >= 0.7

    def test_no_facts_present(self, mock_llm_client):
        metric = FactRecallMetric(mock_llm_client)
        email = "Hello, this is a generic email about nothing related."
        facts = ["Meeting on April 7th", "Budget overrun 12%"]
        score = metric._automated_score(email, facts)
        assert score < 0.5

    def test_partial_facts(self, mock_llm_client):
        metric = FactRecallMetric(mock_llm_client)
        email = "We had a meeting on Monday to discuss the project."
        facts = ["Meeting on Monday", "Budget is $50,000", "Deadline is Friday"]
        score = metric._automated_score(email, facts)
        assert 0.2 < score < 0.8

    def test_empty_facts_returns_one(self, mock_llm_client):
        metric = FactRecallMetric(mock_llm_client)
        score = metric._automated_score("Some email text", [])
        assert score == 1.0


class TestToneAccuracyAutomated:
    """Tests for tone accuracy automated scoring (lexicon analysis)."""

    def test_formal_tone_detected(self, mock_llm_client):
        metric = ToneAccuracyMetric(mock_llm_client)
        email = "Dear Sir, I am writing to respectfully request your assistance. Sincerely, regards."
        score = metric._automated_score(email, "formal")
        assert score >= 0.5

    def test_casual_tone_detected(self, mock_llm_client):
        metric = ToneAccuracyMetric(mock_llm_client)
        email = "Hey! Just wanted to say thanks for the awesome help. Cheers!"
        score = metric._automated_score(email, "casual")
        assert score >= 0.5

    def test_urgent_tone_detected(self, mock_llm_client):
        metric = ToneAccuracyMetric(mock_llm_client)
        email = "URGENT: Action required immediately. Critical deadline approaching. Escalate now."
        score = metric._automated_score(email, "urgent")
        assert score >= 0.5

    def test_empathetic_tone_detected(self, mock_llm_client):
        metric = ToneAccuracyMetric(mock_llm_client)
        email = "I understand how you feel and I'm sorry for the concern. We care about your situation."
        score = metric._automated_score(email, "empathetic")
        assert score >= 0.5

    def test_wrong_tone_penalized(self, mock_llm_client):
        metric = ToneAccuracyMetric(mock_llm_client)
        # Casual email scored against formal tone
        email = "Hey! Gonna grab lunch? Awesome, lol yeah!"
        score = metric._automated_score(email, "formal")
        assert score < 0.7


class TestConcisenessAutomated:
    """Tests for conciseness metric automated components."""

    def test_word_count_ratio_same_length(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        generated = "This is a test email with some words."
        reference = "This is a reference with some words."
        ratio = metric._word_count_ratio(generated, reference)
        assert ratio >= 0.8

    def test_word_count_ratio_verbose(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        generated = "This is a very very long verbose email " * 10
        reference = "This is a short email."
        ratio = metric._word_count_ratio(generated, reference)
        assert ratio < 0.3

    def test_word_count_ratio_empty_generated(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        ratio = metric._word_count_ratio("", "Reference email")
        assert ratio == 0.0

    def test_sentence_length_score_ideal(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        # 15 words per sentence — ideal range
        text = "This is a nicely structured sentence with about fifteen words in it. Another good sentence here with similar length and structure."
        score = metric._sentence_length_score(text)
        assert score >= 0.7

    def test_sentence_length_score_too_long(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        text = " ".join(["word"] * 50) + "."
        score = metric._sentence_length_score(text)
        assert score < 0.5

    def test_readability_score_range(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        text = "This is a simple email. It has short sentences. The words are common."
        score = metric._readability_score(text)
        assert 0.0 <= score <= 1.0

    def test_syllable_count(self, mock_llm_client):
        metric = ConcisenessMetric(mock_llm_client)
        assert metric._count_syllables("hello") == 2
        assert metric._count_syllables("the") == 1
        assert metric._count_syllables("beautiful") == 3
        assert metric._count_syllables("a") == 1
