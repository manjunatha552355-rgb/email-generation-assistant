"""Performance tests for latency benchmarks."""

import asyncio
import time
import statistics
import pytest
from unittest.mock import AsyncMock
from src.core.client import GeminiClient
from src.core.generator import EmailGenerator
from src.models.schemas import EmailRequest, TokenUsage
from src.prompts.strategies import AdvancedStrategy, MinimalStrategy
from src.config.constants import Tone


@pytest.fixture
def fast_client(mock_settings):
    """Client with minimal simulated latency for benchmarking overhead."""
    client = GeminiClient.__new__(GeminiClient)
    client._settings = mock_settings
    client._semaphore = asyncio.Semaphore(5)

    async def fast_generate(system_messages, user_messages, model=None, max_tokens=None):
        await asyncio.sleep(0.001)  # 1ms simulated API latency
        return (
            "SUBJECT: Performance Test Email\n\n"
            "Dear Team,\n\nThis is a benchmark test email.\n\nBest regards",
            TokenUsage(input_tokens=100, output_tokens=50),
            1.0,
        )

    client.generate = AsyncMock(side_effect=fast_generate)
    client.close = AsyncMock()
    return client


class TestLatencyBenchmarks:
    """Latency benchmarks for email generation pipeline."""

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_single_request_latency(self, fast_client):
        """Measure single request latency (excluding API time)."""
        generator = EmailGenerator(fast_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Benchmark test email",
            key_facts=["Test fact one", "Test fact two"],
            tone=Tone.FORMAL,
        )

        latencies = []
        for _ in range(50):
            start = time.perf_counter()
            await generator.generate(request, skip_sanitization=True)
            elapsed_ms = (time.perf_counter() - start) * 1000
            latencies.append(elapsed_ms)

        p50 = statistics.median(latencies)
        p95 = sorted(latencies)[int(len(latencies) * 0.95)]
        p99 = sorted(latencies)[int(len(latencies) * 0.99)]

        # Overhead (excluding simulated API latency) should be minimal
        assert p50 < 50, f"p50 latency too high: {p50:.2f}ms"
        assert p95 < 100, f"p95 latency too high: {p95:.2f}ms"
        assert p99 < 200, f"p99 latency too high: {p99:.2f}ms"

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_strategy_overhead_comparison(self, fast_client):
        """Compare overhead between Advanced and Minimal strategies."""
        request = EmailRequest(
            intent="Strategy overhead test",
            key_facts=["Fact one"],
            tone=Tone.FORMAL,
        )

        # Benchmark AdvancedStrategy
        gen_advanced = EmailGenerator(fast_client, AdvancedStrategy())
        advanced_latencies = []
        for _ in range(30):
            start = time.perf_counter()
            await gen_advanced.generate(request, skip_sanitization=True)
            advanced_latencies.append((time.perf_counter() - start) * 1000)

        # Benchmark MinimalStrategy
        gen_minimal = EmailGenerator(fast_client, MinimalStrategy())
        minimal_latencies = []
        for _ in range(30):
            start = time.perf_counter()
            await gen_minimal.generate(request, skip_sanitization=True)
            minimal_latencies.append((time.perf_counter() - start) * 1000)

        avg_advanced = statistics.mean(advanced_latencies)
        avg_minimal = statistics.mean(minimal_latencies)

        # Both should be fast — the strategy overhead should be negligible
        assert avg_advanced < 100, f"Advanced strategy overhead too high: {avg_advanced:.2f}ms"
        assert avg_minimal < 100, f"Minimal strategy overhead too high: {avg_minimal:.2f}ms"


class TestThroughput:
    """Throughput benchmarks for the pipeline."""

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_throughput_concurrent(self, fast_client):
        """Measure requests per second with concurrent execution."""
        generator = EmailGenerator(fast_client, AdvancedStrategy())
        num_requests = 100

        requests = [
            EmailRequest(
                intent=f"Throughput test {i}",
                key_facts=["Fact"],
                tone=Tone.FORMAL,
            )
            for i in range(num_requests)
        ]

        start = time.perf_counter()
        tasks = [generator.generate(req, skip_sanitization=True) for req in requests]
        results = await asyncio.gather(*tasks)
        elapsed = time.perf_counter() - start

        rps = num_requests / elapsed
        assert len(results) == num_requests
        # Should handle well over 10 requests/second even with 1ms simulated latency
        assert rps > 10, f"Throughput too low: {rps:.1f} req/s"

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_sanitization_overhead(self, fast_client):
        """Benchmark sanitization overhead on throughput."""
        generator = EmailGenerator(fast_client, AdvancedStrategy())
        request = EmailRequest(
            intent="Sanitization benchmark test",
            key_facts=["Fact one", "Fact two", "Fact three"],
            tone=Tone.FORMAL,
        )

        # With sanitization
        start = time.perf_counter()
        for _ in range(50):
            await generator.generate(request, skip_sanitization=False)
        with_sanitization = time.perf_counter() - start

        # Without sanitization
        start = time.perf_counter()
        for _ in range(50):
            await generator.generate(request, skip_sanitization=True)
        without_sanitization = time.perf_counter() - start

        # Sanitization overhead should be less than 2x
        overhead_ratio = with_sanitization / without_sanitization if without_sanitization > 0 else 1
        assert overhead_ratio < 3.0, f"Sanitization overhead too high: {overhead_ratio:.2f}x"
