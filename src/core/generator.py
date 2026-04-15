"""Email generation orchestrator — connects sanitizer, strategy, and API client."""

import re
from src.core.client import GeminiClient
from src.core.sanitizer import sanitize_input
from src.models.schemas import EmailRequest, EmailResponse
from src.prompts.strategies import PromptStrategy


class EmailGenerator:
    """Generates professional emails by orchestrating prompt strategy and API client."""

    def __init__(self, client: GeminiClient, strategy: PromptStrategy):
        self._client = client
        self._strategy = strategy

    @property
    def strategy_name(self) -> str:
        return self._strategy.name

    async def generate(
        self,
        request: EmailRequest,
        model: str | None = None,
        skip_sanitization: bool = False,
    ) -> EmailResponse:
        """Generate an email from a validated request.

        Args:
            request: Validated EmailRequest.
            model: Optional model override.
            skip_sanitization: Skip input sanitization (for pre-sanitized inputs).

        Returns:
            EmailResponse with subject, body, and metadata.
        """
        if not skip_sanitization:
            sanitized_intent, sanitized_facts, _ = sanitize_input(
                request.intent, request.key_facts, request.tone.value
            )
            request = EmailRequest(
                intent=sanitized_intent,
                key_facts=sanitized_facts,
                tone=request.tone,
            )

        system_messages, user_messages = self._strategy.build_messages(request)

        response_text, token_usage, latency_ms = await self._client.generate(
            system_messages=system_messages,
            user_messages=user_messages,
            model=model,
        )

        subject, body = self._parse_response(response_text)

        return EmailResponse(
            subject=subject,
            body=body,
            model_used=model or "default",
            strategy_used=self._strategy.name,
            latency_ms=latency_ms,
            token_usage=token_usage,
        )

    @staticmethod
    def _parse_response(text: str) -> tuple[str, str]:
        """Parse the LLM response into subject and body.

        Expected format:
        SUBJECT: <subject line>

        <body>
        """
        text = text.strip()

        # Try to extract SUBJECT: line
        subject_match = re.match(
            r"(?:SUBJECT|Subject|subject)\s*:\s*(.+?)(?:\n\n|\n)",
            text,
            re.DOTALL,
        )

        if subject_match:
            subject = subject_match.group(1).strip()
            body = text[subject_match.end():].strip()
        else:
            # Fallback: use first line as subject
            lines = text.split("\n", 1)
            subject = lines[0].strip()
            body = lines[1].strip() if len(lines) > 1 else ""

        # Clean up any residual markers
        subject = re.sub(r"^\*+|\*+$", "", subject).strip()
        body = re.sub(r"^\*+Body\*+:?\s*", "", body, flags=re.IGNORECASE).strip()

        return subject, body
