"""CLI entry point for the Email Generation Assistant."""

import asyncio
import json
import logging
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from src.config.settings import Settings
from src.config.constants import Tone
from src.core.client import GeminiClient
from src.core.generator import EmailGenerator
from src.evaluation.evaluator import EvaluationRunner
from src.evaluation.reporter import EvaluationReporter
from src.evaluation.scenarios import load_scenarios
from src.comparison.runner import ComparisonRunner
from src.comparison.analyzer import ComparisonAnalyzer
from src.models.schemas import EmailRequest
from src.core.storage import save_email
from src.prompts.strategies import AdvancedStrategy, MinimalStrategy

app = typer.Typer(
    name="email-assistant",
    help="Professional Email Generation Assistant with LLM-powered evaluation",
)
console = Console()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def get_settings() -> Settings:
    """Load settings, fail fast if API key is missing."""
    try:
        return Settings()
    except Exception as e:
        console.print(f"[red]Configuration error: {e}[/red]")
        console.print("Ensure GOOGLE_API_KEY is set in .env or environment.")
        raise typer.Exit(1)


@app.command()
def generate(
    intent: str = typer.Option(..., "--intent", "-i", help="Email intent/purpose"),
    facts: list[str] = typer.Option(..., "--fact", "-f", help="Key facts (repeatable)"),
    tone: str = typer.Option("formal", "--tone", "-t", help="Tone: formal|casual|urgent|empathetic"),
    model: str = typer.Option(None, "--model", "-m", help="Model override"),
    strategy: str = typer.Option("advanced", "--strategy", "-s", help="Strategy: advanced|minimal"),
):
    """Generate a professional email from intent, facts, and tone."""
    settings = get_settings()

    async def _run():
        client = GeminiClient(settings)
        try:
            strat = AdvancedStrategy() if strategy == "advanced" else MinimalStrategy()
            generator = EmailGenerator(client, strat)

            request = EmailRequest(
                intent=intent,
                key_facts=facts,
                tone=Tone(tone),
            )

            console.print("\n[bold]Generating email...[/bold]\n")
            response = await generator.generate(request, model=model)

            console.print(f"[bold cyan]SUBJECT:[/bold cyan] {response.subject}\n")
            console.print(response.body)
            console.print(f"\n[dim]Model: {response.model_used} | "
                         f"Strategy: {response.strategy_used} | "
                         f"Latency: {response.latency_ms:.0f}ms | "
                         f"Tokens: {response.token_usage.total_tokens}[/dim]")

            # Save to generated_emails/<tone>/
            saved_path = save_email(
                subject=response.subject,
                body=response.body,
                intent=intent,
                tone=tone,
                strategy=response.strategy_used,
                model=response.model_used,
                latency_ms=round(response.latency_ms, 1),
                input_tokens=response.token_usage.input_tokens,
                output_tokens=response.token_usage.output_tokens,
            )
            console.print(f"\n[green]Saved to:[/green] {saved_path}")
        finally:
            await client.close()

    asyncio.run(_run())


@app.command()
def evaluate(
    scenarios_path: str = typer.Option(None, "--scenarios", help="Path to scenarios JSON"),
    model: str = typer.Option(None, "--model", "-m", help="Model override"),
    strategy: str = typer.Option("advanced", "--strategy", "-s", help="Strategy: advanced|minimal"),
    output_dir: str = typer.Option("reports", "--output", "-o", help="Output directory"),
):
    """Run evaluation on all 10 test scenarios."""
    settings = get_settings()

    async def _run():
        client = GeminiClient(settings)
        try:
            scenarios = load_scenarios(scenarios_path)
            strat = AdvancedStrategy() if strategy == "advanced" else MinimalStrategy()
            runner = EvaluationRunner(client, strat, model or settings.primary_model)

            console.print(f"\n[bold]Running evaluation: {len(scenarios)} scenarios...[/bold]\n")
            report = await runner.run(scenarios)

            reporter = EvaluationReporter(output_dir)
            json_path = reporter.save_json(report)
            csv_path = reporter.save_csv(report)

            console.print(reporter.format_summary(report))
            console.print(f"\n[green]Reports saved:[/green]")
            console.print(f"  JSON: {json_path}")
            console.print(f"  CSV:  {csv_path}")
        finally:
            await client.close()

    asyncio.run(_run())


@app.command()
def compare(
    scenarios_path: str = typer.Option(None, "--scenarios", help="Path to scenarios JSON"),
    model_a: str = typer.Option(None, "--model-a", help="First model"),
    model_b: str = typer.Option(None, "--model-b", help="Second model"),
    output_dir: str = typer.Option("reports", "--output", "-o", help="Output directory"),
):
    """Compare two model/strategy configurations on the same scenarios."""
    settings = get_settings()

    async def _run():
        client = GeminiClient(settings)
        try:
            scenarios = load_scenarios(scenarios_path)
            m_a = model_a or settings.primary_model
            m_b = model_b or settings.primary_model

            runner = ComparisonRunner(client)
            console.print(f"\n[bold]Running comparison:[/bold]")
            console.print(f"  Config A: {m_a} / advanced")
            console.print(f"  Config B: {m_b} / minimal\n")

            report_a, report_b = await runner.run(
                scenarios,
                strategy_a=AdvancedStrategy(),
                strategy_b=MinimalStrategy(),
                model_a=m_a,
                model_b=m_b,
            )

            # Save individual reports
            reporter = EvaluationReporter(output_dir)
            reporter.save_json(report_a, "evaluation_config_a.json")
            reporter.save_csv(report_a, "evaluation_config_a.csv")
            reporter.save_json(report_b, "evaluation_config_b.json")
            reporter.save_csv(report_b, "evaluation_config_b.csv")

            # Comparison analysis
            analyzer = ComparisonAnalyzer()
            analysis = analyzer.analyze(report_a, report_b)
            markdown_report = analyzer.generate_report(analysis)

            # Save comparison report
            comparison_path = Path(output_dir) / "comparison_analysis.md"
            comparison_path.write_text(markdown_report, encoding="utf-8")

            # Save analysis JSON
            analysis_json_path = Path(output_dir) / "comparison_analysis.json"
            with open(analysis_json_path, "w", encoding="utf-8") as f:
                json.dump(analysis, f, indent=2)

            console.print(reporter.format_summary(report_a))
            console.print(reporter.format_summary(report_b))
            console.print(f"\n[bold]Comparison Analysis:[/bold]\n")
            console.print(markdown_report)
            console.print(f"\n[green]All reports saved to {output_dir}/[/green]")
        finally:
            await client.close()

    asyncio.run(_run())


if __name__ == "__main__":
    app()
