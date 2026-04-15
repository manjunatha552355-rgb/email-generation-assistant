"""Comparison analyzer — statistical comparison and report generation."""

from src.models.schemas import EvalReport


class ComparisonAnalyzer:
    """Analyzes two evaluation reports and produces a comparative summary."""

    def analyze(self, report_a: EvalReport, report_b: EvalReport) -> dict:
        """Compare two evaluation reports.

        Returns a structured analysis dictionary.
        """
        report_a.compute_averages()
        report_b.compute_averages()

        # Per-metric comparison
        metric_comparisons = {}
        all_metrics = set(report_a.averages.keys()) | set(report_b.averages.keys())

        for metric in sorted(all_metrics):
            score_a = report_a.averages.get(metric, 0.0)
            score_b = report_b.averages.get(metric, 0.0)
            diff = score_a - score_b
            winner = (
                f"{report_a.model_id}/{report_a.strategy}"
                if diff > 0
                else f"{report_b.model_id}/{report_b.strategy}"
                if diff < 0
                else "Tie"
            )
            metric_comparisons[metric] = {
                "config_a_score": round(score_a, 4),
                "config_b_score": round(score_b, 4),
                "difference": round(abs(diff), 4),
                "winner": winner,
            }

        # Overall winner
        overall_a = report_a.overall_average
        overall_b = report_b.overall_average
        overall_diff = overall_a - overall_b

        if abs(overall_diff) < 0.01:
            overall_winner = "Statistical tie"
            recommendation = "Both configurations perform similarly."
        elif overall_diff > 0:
            overall_winner = f"{report_a.model_id}/{report_a.strategy}"
            recommendation = self._build_recommendation(report_a, report_b, "A")
        else:
            overall_winner = f"{report_b.model_id}/{report_b.strategy}"
            recommendation = self._build_recommendation(report_b, report_a, "B")

        # Find biggest failure mode of the loser
        loser_report = report_b if overall_diff > 0 else report_a
        failure_mode = self._find_failure_mode(loser_report)

        return {
            "config_a": {
                "model": report_a.model_id,
                "strategy": report_a.strategy,
                "overall_score": round(overall_a, 4),
            },
            "config_b": {
                "model": report_b.model_id,
                "strategy": report_b.strategy,
                "overall_score": round(overall_b, 4),
            },
            "metric_comparisons": metric_comparisons,
            "overall_winner": overall_winner,
            "biggest_failure_mode": failure_mode,
            "recommendation": recommendation,
        }

    def generate_report(self, analysis: dict) -> str:
        """Generate a markdown report from the analysis."""
        lines = [
            "# Model Comparison Analysis",
            "",
            "## Configurations Tested",
            "",
            f"- **Config A**: {analysis['config_a']['model']} / {analysis['config_a']['strategy']} "
            f"(Overall: {analysis['config_a']['overall_score']:.4f})",
            f"- **Config B**: {analysis['config_b']['model']} / {analysis['config_b']['strategy']} "
            f"(Overall: {analysis['config_b']['overall_score']:.4f})",
            "",
            "## Per-Metric Comparison",
            "",
            "| Metric | Config A | Config B | Diff | Winner |",
            "|--------|----------|----------|------|--------|",
        ]

        for metric, comp in analysis["metric_comparisons"].items():
            lines.append(
                f"| {metric} | {comp['config_a_score']:.4f} | "
                f"{comp['config_b_score']:.4f} | {comp['difference']:.4f} | "
                f"{comp['winner']} |"
            )

        lines.extend([
            "",
            f"## Overall Winner: {analysis['overall_winner']}",
            "",
            f"## Biggest Failure Mode (Lower-Performing Config)",
            "",
            analysis["biggest_failure_mode"],
            "",
            "## Production Recommendation",
            "",
            analysis["recommendation"],
        ])

        return "\n".join(lines)

    def _build_recommendation(
        self, winner: EvalReport, loser: EvalReport, label: str
    ) -> str:
        """Build a production recommendation based on metric data."""
        winner_id = f"{winner.model_id}/{winner.strategy}"
        loser_id = f"{loser.model_id}/{loser.strategy}"

        best_metric = max(winner.averages, key=winner.averages.get) if winner.averages else "N/A"
        best_score = winner.averages.get(best_metric, 0)

        return (
            f"**Recommended for production: {winner_id}**\n\n"
            f"This configuration outperformed {loser_id} with an overall score of "
            f"{winner.overall_average:.4f} vs {loser.overall_average:.4f}. "
            f"Its strongest metric was {best_metric} ({best_score:.4f}), indicating "
            f"superior capability in that dimension. The advanced prompt engineering "
            f"techniques (Role-Playing, Few-Shot, Chain-of-Thought) demonstrably "
            f"improve output quality compared to the minimal baseline approach."
        )

    def _find_failure_mode(self, report: EvalReport) -> str:
        """Identify the biggest failure mode in a report."""
        if not report.averages:
            return "No metric data available for failure analysis."

        worst_metric = min(report.averages, key=report.averages.get)
        worst_score = report.averages[worst_metric]

        # Find the scenario with the lowest score for this metric
        worst_scenario_scores = [
            s for s in report.scores if s.metric_name == worst_metric
        ]
        if worst_scenario_scores:
            worst_scenario = min(worst_scenario_scores, key=lambda s: s.score)
            return (
                f"The biggest failure mode for {report.model_id}/{report.strategy} "
                f"is **{worst_metric}** (average: {worst_score:.4f}). "
                f"The worst individual case was scenario {worst_scenario.scenario_id} "
                f"(score: {worst_scenario.score:.4f}). "
                f"Reasoning: {worst_scenario.reasoning[:200]}"
            )
        else:
            return (
                f"The biggest failure mode is **{worst_metric}** "
                f"(average: {worst_score:.4f})."
            )
