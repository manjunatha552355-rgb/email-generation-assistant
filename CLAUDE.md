# CLAUDE.md — Email Generation Assistant

## Project Overview
Production-ready Email Generation Assistant powered by Google Gemini API. Generates professional emails from intent, key facts, and tone using advanced prompt engineering (Role-Playing + Few-Shot + Chain-of-Thought). Includes a custom evaluation framework with 3 metrics, model comparison analysis, and a professional web UI.

## Tech Stack
- Python 3.11+ (async-first)
- Google GenAI SDK (`google-genai`) for LLM calls
- Pydantic v2 + pydantic-settings for models and env config
- Tenacity for retry with exponential backoff
- FastAPI + uvicorn for web server
- Vanilla HTML/CSS/JS for frontend (no Node.js)
- pytest + pytest-asyncio for testing
- Typer + Rich for CLI
- No ORM, no database — file-based data (JSON/CSV)

## Common Commands
```bash
# Start the web UI (http://localhost:8000)
python -m src.web.server

# Run all tests
python -m pytest tests/ -v

# Run by category
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/stress/ -v
python -m pytest tests/performance/ -v
python -m pytest tests/security/ -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=term-missing

# Generate an email (CLI)
python -m src.cli generate --intent "Follow up" --fact "Met Monday" --tone formal

# Run evaluation
python -m src.cli evaluate --strategy advanced --output reports/

# Run model comparison
python -m src.cli compare --output reports/
```

## File Structure
```
src/config/          — Settings (env-based), constants, Tone enum
src/models/          — Pydantic schemas: EmailRequest, EmailResponse, EvalScore, EvalReport
src/prompts/         — templates.py (system/user prompts), strategies.py (Advanced/Minimal)
src/core/            — client.py (Gemini API wrapper), generator.py, sanitizer.py
src/evaluation/      — metrics/ (3 custom), evaluator.py, reporter.py, scenarios.py
src/comparison/      — runner.py, analyzer.py
src/cli.py           — Typer CLI entry point
src/web/             — FastAPI app, static assets (HTML/CSS/JS frontend)
tests/{unit,integration,stress,performance,security}/
data/scenarios.json  — 10 test scenarios with human reference emails
.AGENT/              — TOON-format agent memory (do not delete)
```

## Code Standards
- All API interactions are async (`async/await`) — never use sync API calls
- Use `asyncio.Semaphore` for rate limiting concurrent API calls
- All user-facing inputs must pass through `sanitize_input()` before processing
- Pydantic models enforce validation at every boundary — never bypass with raw dicts
- Use `snake_case` for variables/files, `PascalCase` for classes, `UPPER_SNAKE_CASE` for constants
- Line length max 100 characters
- Type hints on all function signatures

## Architecture Patterns
- **Strategy Pattern**: `PromptStrategy` ABC with `AdvancedStrategy` and `MinimalStrategy`
- **Hybrid Metrics**: Each metric blends automated scoring + LLM-as-Judge (weighted)
- **Response Parsing**: `EmailGenerator._parse_response()` extracts SUBJECT/body from LLM output
- **Retry Logic**: Tenacity retries on `ServerError`, `ConnectionError`, `TimeoutError` — never retry client errors
- **Web Layer**: FastAPI serves both API endpoints and static frontend

## Evaluation Metrics
1. **Fact Recall** — 0.3 * token_overlap + 0.7 * LLM judge (present/partial/missing)
2. **Tone Accuracy** — 0.3 * lexicon_analysis + 0.7 * LLM judge (1-5 scale)
3. **Conciseness & Clarity** — 0.4 * word_ratio + 0.1 * sentence_len + 0.1 * readability + 0.4 * LLM judge

## Commit Format
- Format: `<type>(<scope>): <description>`
- Types: feat | fix | docs | refactor | test | chore
- Keep subject under 72 characters

## Never Do
- Never hardcode API keys — always use `.env` via pydantic-settings
- Never commit `.env` files (only `.env.example`)
- Never skip input sanitization in any user-facing path
- Never use sync API calls — always async
- Never overwrite `@crt` timestamps in `.AGENT/` memory files
- Never modify `.AGENT/` SKILL.md files
- Never add `console.log` or `print()` in production code — use `logging`
- Never bypass Pydantic validation with raw dictionaries

## Testing Rules
- All tests must pass before any PR or deploy
- Mock the LLM client in tests — never make real API calls in CI
- Security tests must cover OWASP injection patterns
- Stress tests validate concurrency up to 50 simultaneous requests
- Performance tests assert p95 latency overhead < 100ms (excluding API time)
- Use `pytest.approx()` for floating-point score comparisons
