"""Evaluation reporter — outputs results as CSV, JSON, and formatted text."""

import csv
import json
from pathlib import Path
from src.models.schemas import EvalReport


class EvaluationReporter:
    """Generates evaluation reports in multiple formats."""

    def __init__(self, output_dir: str | Path = "reports"):
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def save_json(self, report: EvalReport, filename: str = "evaluation_report.json") -> Path:
        """Save evaluation report as JSON."""
        path = self._output_dir / filename
        data = {
            "model_id": report.model_id,
            "strategy": report.strategy,
            "metric_definitions": {
                "fact_recall": {
                    "description": "Measures completeness of key fact integration (0-1)",
                    "logic": "0.3 * token_overlap + 0.7 * LLM_judge_assessment",
                },
                "tone_accuracy": {
                    "description": "Measures alignment between requested and delivered tone (0-1)",
                    "logic": "0.3 * lexicon_analysis + 0.7 * LLM_judge_rating",
                },
                "conciseness_clarity": {
                    "description": "Measures email conciseness, readability, and clarity (0-1)",
                    "logic": "0.4 * word_ratio + 0.1 * sentence_len + 0.1 * readability + 0.4 * LLM_judge",
                },
            },
            "scores": [
                {
                    "scenario_id": s.scenario_id,
                    "metric_name": s.metric_name,
                    "score": s.score,
                    "reasoning": s.reasoning,
                }
                for s in report.scores
            ],
            "averages": report.averages,
            "overall_average": report.overall_average,
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return path

    def save_csv(self, report: EvalReport, filename: str = "evaluation_report.csv") -> Path:
        """Save evaluation scores as CSV."""
        path = self._output_dir / filename

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["scenario_id", "metric_name", "score", "reasoning"])

            for score in report.scores:
                writer.writerow([
                    score.scenario_id,
                    score.metric_name,
                    f"{score.score:.4f}",
                    score.reasoning,
                ])

            # Write averages as summary rows
            writer.writerow([])
            writer.writerow(["AVERAGES", "", "", ""])
            for metric_name, avg in report.averages.items():
                writer.writerow(["AVG", metric_name, f"{avg:.4f}", ""])
            writer.writerow(["OVERALL", "all_metrics", f"{report.overall_average:.4f}", ""])

        return path

    def format_summary(self, report: EvalReport) -> str:
        """Format a human-readable summary of the evaluation."""
        lines = [
            f"{'='*60}",
            f"  Evaluation Report: {report.model_id} / {report.strategy}",
            f"{'='*60}",
            "",
        ]

        # Per-scenario breakdown
        scenarios_by_id: dict[int, list] = {}
        for score in report.scores:
            scenarios_by_id.setdefault(score.scenario_id, []).append(score)

        for sid in sorted(scenarios_by_id):
            lines.append(f"  Scenario {sid}:")
            for score in scenarios_by_id[sid]:
                bar = self._score_bar(score.score)
                lines.append(f"    {score.metric_name:<25} {score.score:.4f} {bar}")
            lines.append("")

        # Averages
        lines.append(f"  {'─'*56}")
        lines.append("  METRIC AVERAGES:")
        for name, avg in report.averages.items():
            bar = self._score_bar(avg)
            lines.append(f"    {name:<25} {avg:.4f} {bar}")

        lines.append(f"\n  OVERALL AVERAGE: {report.overall_average:.4f}")
        lines.append(f"{'='*60}")

        return "\n".join(lines)

    @staticmethod
    def _score_bar(score: float, width: int = 20) -> str:
        """Create a simple ASCII progress bar."""
        filled = int(score * width)
        return f"[{'#' * filled}{'.' * (width - filled)}]"
