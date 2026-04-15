"""Pydantic data models for the email generation assistant."""

from pydantic import BaseModel, Field, field_validator
from src.config.constants import Tone, MAX_INTENT_LENGTH, MAX_FACT_LENGTH, MAX_FACTS_COUNT


class EmailRequest(BaseModel):
    """Input schema for email generation."""

    intent: str = Field(
        ...,
        min_length=5,
        max_length=MAX_INTENT_LENGTH,
        description="The core purpose of the email",
    )
    key_facts: list[str] = Field(
        ...,
        min_length=1,
        max_length=MAX_FACTS_COUNT,
        description="Bullet points of information to include",
    )
    tone: Tone = Field(..., description="Desired email tone")

    @field_validator("intent")
    @classmethod
    def intent_not_empty(cls, v: str) -> str:
        stripped = v.strip()
        if len(stripped) < 5:
            raise ValueError("Intent must be at least 5 characters after trimming")
        return stripped

    @field_validator("key_facts")
    @classmethod
    def facts_not_empty(cls, v: list[str]) -> list[str]:
        cleaned = []
        for fact in v:
            stripped = fact.strip()
            if not stripped:
                continue
            if len(stripped) > MAX_FACT_LENGTH:
                raise ValueError(f"Each fact must be under {MAX_FACT_LENGTH} characters")
            cleaned.append(stripped)
        if not cleaned:
            raise ValueError("At least one non-empty fact is required")
        return cleaned


class TokenUsage(BaseModel):
    """Token usage from an API call."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class EmailResponse(BaseModel):
    """Output schema from email generation."""

    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email body text")
    model_used: str = Field(..., description="Model identifier used")
    strategy_used: str = Field(..., description="Prompt strategy used")
    latency_ms: float = Field(..., ge=0, description="Generation latency in ms")
    token_usage: TokenUsage = Field(default_factory=TokenUsage)


class EvalScore(BaseModel):
    """Score for a single metric on a single scenario."""

    scenario_id: int = Field(..., ge=1, le=100)
    metric_name: str
    score: float = Field(..., ge=0.0, le=1.0)
    reasoning: str = ""


class EvalReport(BaseModel):
    """Complete evaluation report for a model/strategy combination."""

    model_id: str
    strategy: str
    scores: list[EvalScore]
    averages: dict[str, float] = Field(default_factory=dict)

    def compute_averages(self) -> None:
        """Compute average scores per metric."""
        from collections import defaultdict

        metric_scores: dict[str, list[float]] = defaultdict(list)
        for s in self.scores:
            metric_scores[s.metric_name].append(s.score)
        self.averages = {
            name: sum(vals) / len(vals) for name, vals in metric_scores.items()
        }

    @property
    def overall_average(self) -> float:
        if not self.averages:
            self.compute_averages()
        return sum(self.averages.values()) / len(self.averages) if self.averages else 0.0
