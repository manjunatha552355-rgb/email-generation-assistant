"""Unit tests for evaluation reporter."""

import json
import csv
import tempfile
from pathlib import Path
import pytest
from src.evaluation.reporter import EvaluationReporter
from src.models.schemas import EvalReport, EvalScore


@pytest.fixture
def sample_report():
    report = EvalReport(
        model_id="test-model",
        strategy="advanced",
        scores=[
            EvalScore(scenario_id=1, metric_name="fact_recall", score=0.85, reasoning="Good"),
            EvalScore(scenario_id=1, metric_name="tone_accuracy", score=0.90, reasoning="Excellent"),
            EvalScore(scenario_id=2, metric_name="fact_recall", score=0.75, reasoning="Decent"),
            EvalScore(scenario_id=2, metric_name="tone_accuracy", score=0.80, reasoning="Good"),
        ],
    )
    report.compute_averages()
    return report


class TestReporterJSON:
    """Tests for JSON report output."""

    def test_save_json(self, sample_report):
        with tempfile.TemporaryDirectory() as tmpdir:
            reporter = EvaluationReporter(tmpdir)
            path = reporter.save_json(sample_report)

            assert path.exists()
            data = json.loads(path.read_text(encoding="utf-8"))
            assert data["model_id"] == "test-model"
            assert data["strategy"] == "advanced"
            assert len(data["scores"]) == 4
            assert "averages" in data
            assert "metric_definitions" in data

    def test_json_has_metric_definitions(self, sample_report):
        with tempfile.TemporaryDirectory() as tmpdir:
            reporter = EvaluationReporter(tmpdir)
            path = reporter.save_json(sample_report)
            data = json.loads(path.read_text(encoding="utf-8"))

            defs = data["metric_definitions"]
            assert "fact_recall" in defs
            assert "tone_accuracy" in defs
            assert "conciseness_clarity" in defs
            for metric_def in defs.values():
                assert "description" in metric_def
                assert "logic" in metric_def


class TestReporterCSV:
    """Tests for CSV report output."""

    def test_save_csv(self, sample_report):
        with tempfile.TemporaryDirectory() as tmpdir:
            reporter = EvaluationReporter(tmpdir)
            path = reporter.save_csv(sample_report)

            assert path.exists()
            with open(path, "r", encoding="utf-8") as f:
                reader = list(csv.reader(f))

            # Header + 4 scores + blank + AVERAGES header + 2 metric avgs + overall
            assert len(reader) >= 5
            assert reader[0] == ["scenario_id", "metric_name", "score", "reasoning"]

    def test_csv_scores_are_numeric(self, sample_report):
        with tempfile.TemporaryDirectory() as tmpdir:
            reporter = EvaluationReporter(tmpdir)
            path = reporter.save_csv(sample_report)

            with open(path, "r", encoding="utf-8") as f:
                reader = list(csv.reader(f))

            for row in reader[1:5]:  # Score rows only
                float(row[2])  # Should not raise


class TestReporterSummary:
    """Tests for formatted summary output."""

    def test_summary_contains_model_info(self, sample_report):
        reporter = EvaluationReporter()
        summary = reporter.format_summary(sample_report)
        assert "test-model" in summary
        assert "advanced" in summary

    def test_summary_contains_scores(self, sample_report):
        reporter = EvaluationReporter()
        summary = reporter.format_summary(sample_report)
        assert "fact_recall" in summary
        assert "tone_accuracy" in summary

    def test_summary_has_progress_bars(self, sample_report):
        reporter = EvaluationReporter()
        summary = reporter.format_summary(sample_report)
        assert "[" in summary
        assert "#" in summary

    def test_score_bar(self):
        bar = EvaluationReporter._score_bar(0.5, 10)
        assert bar == "[#####.....]"

        bar = EvaluationReporter._score_bar(1.0, 10)
        assert bar == "[##########]"

        bar = EvaluationReporter._score_bar(0.0, 10)
        assert bar == "[..........]"
