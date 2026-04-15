"""Security tests for input validation edge cases."""

import pytest
from src.core.sanitizer import sanitize_input, sanitize_text, InputValidationError
from src.models.schemas import EmailRequest
from src.config.constants import Tone
from pydantic import ValidationError


class TestXSSVectors:
    """Tests for XSS-style attack vectors in email inputs."""

    def test_img_tag_onerror(self):
        result = sanitize_text('Hello <img src=x onerror="alert(1)"> world')
        assert "<img" not in result
        assert "onerror" not in result

    def test_anchor_javascript(self):
        result = sanitize_text('Click <a href="javascript:alert(1)">here</a>')
        assert "<a" not in result
        assert "javascript:" not in result

    def test_event_handler_injection(self):
        result = sanitize_text('<div onmouseover="steal()">Hover me</div>')
        assert "<div" not in result
        assert "onmouseover" not in result

    def test_style_tag(self):
        result = sanitize_text('<style>body{display:none}</style>Content')
        assert "<style>" not in result


class TestSQLInjectionVectors:
    """Tests that SQL-like payloads are handled safely (not that they'd reach a DB)."""

    def test_sql_union(self):
        # Should not crash or cause issues
        result = sanitize_text("Email about ' UNION SELECT * FROM users --")
        assert result  # Should pass through (no SQL context to exploit)

    def test_sql_drop(self):
        result = sanitize_text("Discuss the DROP TABLE accounts issue")
        assert result  # Legitimate text that happens to contain SQL keywords

    def test_sql_semicolon_chain(self):
        result = sanitize_text("Topic: performance; DELETE FROM logs;")
        assert result


class TestBoundaryInputs:
    """Tests for input boundary conditions."""

    def test_minimum_intent_length(self):
        req = EmailRequest(
            intent="Hello",  # Exactly 5 chars
            key_facts=["A fact"],
            tone=Tone.FORMAL,
        )
        assert req.intent == "Hello"

    def test_below_minimum_intent(self):
        with pytest.raises(ValidationError):
            EmailRequest(intent="Hi", key_facts=["Fact"], tone=Tone.FORMAL)

    def test_maximum_intent_length(self):
        req = EmailRequest(
            intent="x" * 500,
            key_facts=["A fact"],
            tone=Tone.FORMAL,
        )
        assert len(req.intent) == 500

    def test_above_maximum_intent(self):
        with pytest.raises(ValidationError):
            EmailRequest(intent="x" * 501, key_facts=["Fact"], tone=Tone.FORMAL)

    def test_single_fact(self):
        req = EmailRequest(
            intent="Valid intent here",
            key_facts=["Single fact"],
            tone=Tone.FORMAL,
        )
        assert len(req.key_facts) == 1

    def test_maximum_facts(self):
        req = EmailRequest(
            intent="Valid intent here",
            key_facts=[f"Fact {i}" for i in range(20)],
            tone=Tone.FORMAL,
        )
        assert len(req.key_facts) == 20

    def test_above_maximum_facts(self):
        with pytest.raises(ValidationError):
            EmailRequest(
                intent="Valid intent",
                key_facts=[f"Fact {i}" for i in range(21)],
                tone=Tone.FORMAL,
            )

    def test_fact_at_max_length(self):
        req = EmailRequest(
            intent="Valid intent here",
            key_facts=["x" * 300],
            tone=Tone.FORMAL,
        )
        assert len(req.key_facts[0]) == 300

    def test_fact_above_max_length(self):
        with pytest.raises(ValidationError):
            EmailRequest(
                intent="Valid intent here",
                key_facts=["x" * 301],
                tone=Tone.FORMAL,
            )


class TestSpecialCharacters:
    """Tests for special character handling."""

    def test_unicode_emoji(self):
        result = sanitize_text("Please send the report ASAP")
        assert result

    def test_newlines_preserved(self):
        result = sanitize_text("Line one\nLine two\nLine three")
        assert "\n" in result

    def test_tabs_preserved(self):
        result = sanitize_text("Column1\tColumn2\tColumn3")
        assert "\t" in result

    def test_curly_braces(self):
        result = sanitize_text("The code uses {brackets} for scope")
        assert "{brackets}" in result

    def test_angle_brackets_in_code(self):
        # Angle brackets are stripped as HTML, which is expected behavior
        result = sanitize_text("Use the function getValue()")
        assert result

    def test_backslash_handling(self):
        result = sanitize_text("Path is C:\\Users\\test\\file.txt")
        assert result

    def test_null_bytes_stripped(self):
        result = sanitize_text("Hello\x00World")
        assert "\x00" not in result
