"""Input sanitization and prompt injection defense."""

import re
import unicodedata
from src.config.constants import INJECTION_PATTERNS, MAX_INPUT_TOTAL_CHARS


class InputValidationError(Exception):
    """Raised when input fails validation or contains injection attempts."""

    def __init__(self, message: str, field: str = ""):
        self.field = field
        super().__init__(message)


def _normalize_unicode(text: str) -> str:
    """Normalize unicode to NFC form and strip control characters."""
    normalized = unicodedata.normalize("NFC", text)
    # Remove control characters except newline, tab, carriage return
    cleaned = "".join(
        ch for ch in normalized
        if unicodedata.category(ch) != "Cc" or ch in ("\n", "\t", "\r")
    )
    return cleaned


def _strip_html_tags(text: str) -> str:
    """Remove HTML/XML tags from text."""
    return re.sub(r"<[^>]+>", "", text)


def _detect_injection(text: str) -> str | None:
    """Check for prompt injection patterns. Returns the matched pattern or None."""
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text):
            return pattern
    return None


def sanitize_text(text: str, field_name: str = "input") -> str:
    """Sanitize a single text field.

    Returns cleaned text or raises InputValidationError.
    """
    if not isinstance(text, str):
        raise InputValidationError(f"{field_name} must be a string", field_name)

    # Normalize unicode
    text = _normalize_unicode(text)

    # Check for injection patterns BEFORE stripping HTML (so <script> is caught)
    injection_match = _detect_injection(text)
    if injection_match:
        raise InputValidationError(
            f"Potentially malicious input detected in {field_name}",
            field_name,
        )

    # Strip HTML tags
    text = _strip_html_tags(text)

    # Check again after stripping (in case injection was hidden)
    injection_match = _detect_injection(text)
    if injection_match:
        raise InputValidationError(
            f"Potentially malicious input detected in {field_name}",
            field_name,
        )

    # Collapse excessive whitespace
    text = re.sub(r"\s{3,}", "  ", text)

    return text.strip()


def sanitize_input(intent: str, key_facts: list[str], tone: str) -> tuple[str, list[str], str]:
    """Sanitize all inputs for email generation.

    Returns (sanitized_intent, sanitized_facts, sanitized_tone).
    Raises InputValidationError for invalid or malicious input.
    """
    # Check total input size
    total_chars = len(intent) + sum(len(f) for f in key_facts) + len(tone)
    if total_chars > MAX_INPUT_TOTAL_CHARS:
        raise InputValidationError(
            f"Total input exceeds maximum of {MAX_INPUT_TOTAL_CHARS} characters"
        )

    sanitized_intent = sanitize_text(intent, "intent")
    sanitized_facts = [sanitize_text(f, f"fact_{i}") for i, f in enumerate(key_facts)]
    sanitized_tone = sanitize_text(tone, "tone").lower()

    # Validate tone value
    valid_tones = {"formal", "casual", "urgent", "empathetic"}
    if sanitized_tone not in valid_tones:
        raise InputValidationError(
            f"Invalid tone '{sanitized_tone}'. Must be one of: {', '.join(sorted(valid_tones))}",
            "tone",
        )

    return sanitized_intent, sanitized_facts, sanitized_tone
