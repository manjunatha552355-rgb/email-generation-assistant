"""FastAPI web server for the Email Generation Assistant."""

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.config.settings import Settings
from src.config.constants import Tone
from src.core.client import GeminiClient
from src.core.generator import EmailGenerator
from src.core.sanitizer import sanitize_input, InputValidationError
from src.core.storage import save_email, list_emails, get_email, get_stats
from src.models.schemas import EmailRequest
from src.prompts.strategies import AdvancedStrategy, MinimalStrategy
from src.evaluation.scenarios import load_scenarios

logger = logging.getLogger(__name__)

_client: GeminiClient | None = None
_settings: Settings | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _client, _settings
    _settings = Settings()
    _client = GeminiClient(_settings)
    logger.info("Email Generation Assistant started")
    yield
    if _client:
        await _client.close()
    logger.info("Email Generation Assistant stopped")


app = FastAPI(
    title="Email Generation Assistant",
    version="2.0.0",
    lifespan=lifespan,
)

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# --- Request/Response Models ---

class GenerateRequest(BaseModel):
    intent: str = Field(..., min_length=5, max_length=500)
    key_facts: list[str] = Field(..., min_length=1)
    tone: str = Field(..., pattern="^(formal|casual|urgent|empathetic)$")
    strategy: str = Field(default="advanced", pattern="^(advanced|minimal)$")


class CompareRequest(BaseModel):
    intent: str = Field(..., min_length=5, max_length=500)
    key_facts: list[str] = Field(..., min_length=1)
    tone_a: str = Field(..., pattern="^(formal|casual|urgent|empathetic)$")
    tone_b: str = Field(..., pattern="^(formal|casual|urgent|empathetic)$")
    strategy: str = Field(default="advanced", pattern="^(advanced|minimal)$")


class GenerateResponse(BaseModel):
    subject: str
    body: str
    model_used: str
    strategy_used: str
    latency_ms: float
    input_tokens: int
    output_tokens: int


class ErrorResponse(BaseModel):
    error: str
    field: str = ""


# --- API Endpoints ---

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    html_path = static_dir / "index.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_email(req: GenerateRequest):
    if not _client:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        sanitized_intent, sanitized_facts, sanitized_tone = sanitize_input(
            req.intent, req.key_facts, req.tone
        )
    except InputValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    strategy = AdvancedStrategy() if req.strategy == "advanced" else MinimalStrategy()
    generator = EmailGenerator(_client, strategy)

    try:
        email_request = EmailRequest(
            intent=sanitized_intent,
            key_facts=sanitized_facts,
            tone=Tone(sanitized_tone),
        )
        response = await generator.generate(
            email_request,
            model=_settings.primary_model,
            skip_sanitization=True,
        )
        result = GenerateResponse(
            subject=response.subject,
            body=response.body,
            model_used=response.model_used,
            strategy_used=response.strategy_used,
            latency_ms=round(response.latency_ms, 1),
            input_tokens=response.token_usage.input_tokens,
            output_tokens=response.token_usage.output_tokens,
        )

        try:
            save_email(
                subject=response.subject,
                body=response.body,
                intent=sanitized_intent,
                tone=sanitized_tone,
                strategy=response.strategy_used,
                model=response.model_used,
                latency_ms=round(response.latency_ms, 1),
                input_tokens=response.token_usage.input_tokens,
                output_tokens=response.token_usage.output_tokens,
            )
        except Exception as e:
            logger.warning(f"Failed to save email to disk: {e}")

        return result
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@app.post("/api/compare")
async def compare_tones(req: CompareRequest):
    """Generate the same email in two different tones side-by-side."""
    if not _client:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        sanitized_intent, sanitized_facts, _ = sanitize_input(
            req.intent, req.key_facts, req.tone_a
        )
    except InputValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    strategy = AdvancedStrategy() if req.strategy == "advanced" else MinimalStrategy()

    async def _gen(tone_str: str) -> dict:
        generator = EmailGenerator(_client, strategy)
        email_request = EmailRequest(
            intent=sanitized_intent,
            key_facts=sanitized_facts,
            tone=Tone(tone_str),
        )
        response = await generator.generate(
            email_request,
            model=_settings.primary_model,
            skip_sanitization=True,
        )
        try:
            save_email(
                subject=response.subject, body=response.body,
                intent=sanitized_intent, tone=tone_str,
                strategy=response.strategy_used, model=response.model_used,
                latency_ms=round(response.latency_ms, 1),
                input_tokens=response.token_usage.input_tokens,
                output_tokens=response.token_usage.output_tokens,
            )
        except Exception:
            pass
        return {
            "tone": tone_str,
            "subject": response.subject,
            "body": response.body,
            "model_used": response.model_used,
            "strategy_used": response.strategy_used,
            "latency_ms": round(response.latency_ms, 1),
            "input_tokens": response.token_usage.input_tokens,
            "output_tokens": response.token_usage.output_tokens,
            "word_count": len(response.body.split()),
        }

    try:
        result_a, result_b = await asyncio.gather(
            _gen(req.tone_a), _gen(req.tone_b)
        )
        return {"email_a": result_a, "email_b": result_b}
    except Exception as e:
        logger.error(f"Comparison failed: {e}")
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


@app.get("/api/scenarios")
async def get_scenarios():
    scenarios = load_scenarios()
    return [
        {
            "id": s.id,
            "intent": s.intent,
            "key_facts": s.key_facts,
            "tone": s.tone,
            "reference_subject": s.reference_subject,
        }
        for s in scenarios
    ]


@app.get("/api/emails")
async def list_saved_emails(tone: str | None = None):
    return list_emails(tone)


@app.get("/api/emails/stats")
async def email_stats():
    return get_stats()


@app.get("/api/emails/{tone}/{filename}")
async def get_saved_email(tone: str, filename: str):
    email = get_email(tone, filename)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return email


@app.get("/api/analytics")
async def get_analytics():
    """Return aggregate analytics for the dashboard."""
    emails = list_emails()
    stats = get_stats()

    if not emails:
        return {
            "total_generated": 0,
            "by_tone": {},
            "by_strategy": {},
            "avg_latency_ms": 0,
            "total_tokens": 0,
            "avg_word_count": 0,
            "recent_emails": [],
            "latency_trend": [],
        }

    by_strategy = {}
    total_latency = 0
    total_tokens = 0
    total_words = 0
    latency_trend = []

    for e in emails:
        s = e.get("strategy", "unknown")
        by_strategy[s] = by_strategy.get(s, 0) + 1
        lat = e.get("latency_ms", 0)
        total_latency += lat
        total_tokens += e.get("input_tokens", 0) + e.get("output_tokens", 0)
        total_words += len(e.get("body", "").split())
        latency_trend.append({
            "timestamp": e.get("timestamp", ""),
            "latency_ms": lat,
            "tone": e.get("tone", ""),
        })

    n = len(emails)
    return {
        "total_generated": stats.get("total", 0),
        "by_tone": stats.get("by_tone", {}),
        "by_strategy": by_strategy,
        "avg_latency_ms": round(total_latency / n, 1) if n else 0,
        "total_tokens": total_tokens,
        "avg_word_count": round(total_words / n) if n else 0,
        "recent_emails": [
            {"subject": e.get("subject", ""), "tone": e.get("tone", ""),
             "timestamp": e.get("timestamp", "")}
            for e in emails[:5]
        ],
        "latency_trend": latency_trend[:20],
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "model": _settings.primary_model if _settings else "unknown"}
