"""Application settings loaded from environment variables."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configuration loaded from .env file or environment variables."""

    google_api_key: str = Field(..., description="Google AI API key")
    primary_model: str = Field(
        default="gemini-3-flash-preview",
        description="Primary model for email generation",
    )
    secondary_model: str = Field(
        default="gemini-3.1-flash-lite-preview",
        description="Secondary model for comparison",
    )
    max_concurrent_requests: int = Field(
        default=5, ge=1, le=20, description="Max concurrent API requests"
    )
    request_timeout_seconds: int = Field(
        default=30, ge=5, le=120, description="Per-request timeout in seconds"
    )
    max_retries: int = Field(
        default=5, ge=1, le=10, description="Max retry attempts for API calls"
    )
    max_tokens: int = Field(
        default=1024, ge=100, le=4096, description="Max tokens in LLM response"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }
