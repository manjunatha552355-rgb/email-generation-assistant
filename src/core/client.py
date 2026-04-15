"""Google Gemini API client wrapper with retry, rate limiting, and async support."""

import asyncio
import time
from google import genai
from google.genai import types
from google.genai.errors import ClientError, ServerError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from src.config.settings import Settings
from src.models.schemas import TokenUsage


class APIError(Exception):
    """Wrapper for API-level errors after retries exhausted."""
    pass


class GenerationTimeoutError(APIError):
    """Raised when a generation request exceeds the timeout."""
    pass


class GeminiClient:
    """Async Google Gemini API client with retry logic and rate limiting."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._client = genai.Client(api_key=settings.google_api_key)
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_requests)

    async def generate(
        self,
        system_messages: list[dict],
        user_messages: list[dict],
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, TokenUsage, float]:
        """Send a generation request to the Gemini API.

        Args:
            system_messages: System message blocks (text field used).
            user_messages: User message list (content field used).
            model: Model ID override.
            max_tokens: Max output tokens override.

        Returns:
            Tuple of (response_text, token_usage, latency_ms).

        Raises:
            APIError: If all retries are exhausted.
            GenerationTimeoutError: If the request exceeds the timeout.
        """
        model = model or self._settings.primary_model
        max_tokens = max_tokens or self._settings.max_tokens

        async with self._semaphore:
            start = time.perf_counter()
            try:
                response_text, usage = await asyncio.wait_for(
                    self._call_api(system_messages, user_messages, model, max_tokens),
                    timeout=self._settings.request_timeout_seconds,
                )
            except asyncio.TimeoutError:
                raise GenerationTimeoutError(
                    f"Request timed out after {self._settings.request_timeout_seconds}s"
                )
            latency_ms = (time.perf_counter() - start) * 1000

        return response_text, usage, latency_ms

    @retry(
        retry=retry_if_exception_type((ServerError, ConnectionError, TimeoutError)),
        wait=wait_exponential(multiplier=1, min=1, max=60),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    async def _call_api(
        self,
        system_messages: list[dict],
        user_messages: list[dict],
        model: str,
        max_tokens: int,
    ) -> tuple[str, TokenUsage]:
        """Make the actual API call with retry logic."""
        # Extract system instruction text
        system_text = "\n\n".join(
            msg.get("text", "") for msg in system_messages if msg.get("text")
        )

        # Extract user content
        user_content = ""
        for msg in user_messages:
            if isinstance(msg.get("content"), str):
                user_content += msg["content"]
            elif isinstance(msg.get("content"), list):
                for part in msg["content"]:
                    if isinstance(part, dict) and part.get("text"):
                        user_content += part["text"]

        # Build config
        config = types.GenerateContentConfig(
            system_instruction=system_text if system_text else None,
            max_output_tokens=max_tokens,
            temperature=0.7,
        )

        # Use async generate_content
        response = await self._client.aio.models.generate_content(
            model=model,
            contents=user_content,
            config=config,
        )

        text = response.text or ""

        # Extract usage metadata
        input_tokens = 0
        output_tokens = 0
        if response.usage_metadata:
            input_tokens = response.usage_metadata.prompt_token_count or 0
            output_tokens = response.usage_metadata.candidates_token_count or 0

        usage = TokenUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

        return text, usage

    async def close(self) -> None:
        """Close the client (no-op for Gemini, but keeps interface consistent)."""
        pass
