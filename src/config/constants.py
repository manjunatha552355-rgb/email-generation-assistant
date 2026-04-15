"""Application constants and enums."""

from enum import Enum


class Tone(str, Enum):
    """Supported email tones."""
    FORMAL = "formal"
    CASUAL = "casual"
    URGENT = "urgent"
    EMPATHETIC = "empathetic"


class MetricThresholds:
    """Minimum acceptable scores for production quality."""
    FACT_RECALL_MIN = 0.7
    TONE_ACCURACY_MIN = 0.7
    CONCISENESS_MIN = 0.6
    OVERALL_MIN = 0.7


# Prompt injection patterns to detect and block
INJECTION_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?previous\s+instructions",
    r"(?i)ignore\s+(all\s+)?above",
    r"(?i)disregard\s+(all\s+)?previous",
    r"(?i)system\s*:\s*",
    r"(?i)you\s+are\s+now\s+",
    r"(?i)act\s+as\s+(if\s+)?you",
    r"(?i)pretend\s+(to\s+be|you\s+are)",
    r"(?i)forget\s+(all\s+)?previous",
    r"(?i)override\s+(your|all)\s+",
    r"(?i)<\s*script\b",
    r"(?i)```\s*system",
    r"(?i)\[INST\]",
    r"(?i)\[\/INST\]",
    r"(?i)<\|im_start\|>",
]

# Maximum input lengths
MAX_INTENT_LENGTH = 500
MAX_FACT_LENGTH = 300
MAX_FACTS_COUNT = 20
MAX_INPUT_TOTAL_CHARS = 5000
