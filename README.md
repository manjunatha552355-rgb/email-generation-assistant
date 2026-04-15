# MailCraft AI — Professional Email Generation Assistant

A production-ready Email Generation Assistant powered by **Google Gemini API** with advanced prompt engineering, custom LLM-based evaluation metrics, model comparison analysis, and a professional web UI.

Built as an AI Engineering assessment demonstrating prompt engineering, evaluation framework design, and full-stack delivery.

---

## Features

| Category | Details |
|----------|---------|
| **Email Generation** | Generates professional, human-quality emails from intent, key facts, and tone |
| **Prompt Engineering** | Advanced strategy: Role-Playing + Few-Shot (4 examples) + Chain-of-Thought (6-step) |
| **3 Custom Metrics** | Fact Recall, Tone Accuracy, Conciseness & Clarity — each a hybrid of automated + LLM-as-Judge |
| **Model Comparison** | Side-by-side evaluation with per-metric statistical analysis and winner detection |
| **4 Tones** | Formal, Casual, Urgent, Empathetic — deeply calibrated with word-count targets and style rules |
| **Security** | Prompt injection defense (14 regex patterns), input sanitization, HTML stripping |
| **Performance** | Async-first, semaphore rate limiting, retry with exponential backoff |
| **Web UI** | 4-page SPA: Compose, Compare, Library, Analytics — dark mode, keyboard shortcuts, animations |
| **File Storage** | Generated emails auto-saved to `generated_emails/<tone>/` with `.txt` and `.json` sidecar |

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/manjunatha552355-rgb/email-generation-assistant.git
cd email-generation-assistant
```

### 2. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install runtime dependencies
pip install google-genai pydantic pydantic-settings tenacity python-dotenv typer rich fastapi uvicorn

# Install dev/test dependencies
pip install pytest pytest-asyncio pytest-cov pytest-timeout
```

### 3. Configure API Key

```bash
cp .env.example .env
```

Edit `.env` and replace `your-google-api-key-here` with your actual Google AI API key from [Google AI Studio](https://aistudio.google.com/apikey).

```env
GOOGLE_API_KEY=your-actual-api-key
PRIMARY_MODEL=gemini-3-flash-preview
SECONDARY_MODEL=gemini-3.1-flash-lite-preview
```

### 4. Run the Web UI

```bash
python -m src.web.server
```

Open **http://localhost:8000** in your browser.

### 5. Run Tests

```bash
# All tests (173 tests)
python -m pytest tests/ -v

# By category
python -m pytest tests/unit/ -v              # 86 unit tests
python -m pytest tests/integration/ -v       # 31 integration tests
python -m pytest tests/stress/ -v            # 4 stress tests
python -m pytest tests/performance/ -v       # 4 performance benchmarks
python -m pytest tests/security/ -v          # 48 security tests

# With coverage
python -m pytest tests/ --cov=src --cov-report=term-missing
```

---

## Usage

### Web UI (Recommended)

```bash
python -m src.web.server
# Open http://localhost:8000
```

The web UI provides 4 pages:

- **Compose** — Generate emails with tone selection, scenario loading, and one-click copy
- **Compare** — Side-by-side generation in two different tones simultaneously
- **Library** — Browse all saved emails filtered by tone, with detail modals
- **Analytics** — Dashboard with total count, latency, tokens, tone distribution chart

**Keyboard shortcuts:** `1-4` navigate pages, `D` toggles dark mode, `Ctrl+Enter` generates, `?` shows all shortcuts.

### CLI

```bash
# Generate a single email
python -m src.cli generate \
  --intent "Follow up after client meeting" \
  --fact "Meeting was on Monday" \
  --fact "Discussed Q3 budget revisions" \
  --tone formal \
  --strategy advanced

# Run evaluation on all 10 scenarios
python -m src.cli evaluate --strategy advanced --output reports/

# Run model/strategy comparison
python -m src.cli compare --output reports/
```

---

## Project Structure

```
email-generation-assistant/
├── src/
│   ├── config/              # Settings (env-based), constants, Tone enum
│   │   ├── settings.py      # Pydantic-settings config from .env
│   │   └── constants.py     # Tone enum, thresholds, injection patterns
│   ├── models/
│   │   └── schemas.py       # EmailRequest, EmailResponse, EvalScore, EvalReport
│   ├── prompts/
│   │   ├── templates.py     # System/user prompt templates (Advanced + Minimal)
│   │   └── strategies.py    # PromptStrategy ABC, AdvancedStrategy, MinimalStrategy
│   ├── core/
│   │   ├── client.py        # GeminiClient — async API wrapper with retry + rate limiting
│   │   ├── generator.py     # EmailGenerator — orchestrates sanitize → prompt → API → parse
│   │   ├── sanitizer.py     # Input validation, injection detection, HTML stripping
│   │   └── storage.py       # File-based email storage (save/list/get/stats)
│   ├── evaluation/
│   │   ├── metrics/
│   │   │   ├── base.py      # BaseMetric ABC with LLM-as-Judge helper
│   │   │   ├── fact_recall.py
│   │   │   ├── tone_accuracy.py
│   │   │   └── conciseness.py
│   │   ├── evaluator.py     # EvaluationRunner — runs all metrics on scenarios
│   │   ├── reporter.py      # JSON/CSV/ASCII output
│   │   └── scenarios.py     # Scenario loader from data/scenarios.json
│   ├── comparison/
│   │   ├── runner.py        # ComparisonRunner — runs eval twice with different configs
│   │   └── analyzer.py      # ComparisonAnalyzer — per-metric winner detection
│   ├── cli.py               # Typer CLI: generate, evaluate, compare
│   └── web/
│       ├── app.py           # FastAPI server with all endpoints
│       ├── server.py        # Uvicorn entry point
│       └── static/
│           └── index.html   # Professional SPA frontend (vanilla HTML/CSS/JS)
├── tests/
│   ├── conftest.py          # Shared fixtures and mock client
│   ├── unit/                # 86 tests: schemas, sanitizer, templates, strategies, metrics, reporter
│   ├── integration/         # 31 tests: generator, evaluator, comparison, web endpoints
│   ├── stress/              # 4 tests: 50 concurrent requests, rate limiting
│   ├── performance/         # 4 tests: p50/p95/p99 latency, throughput
│   └── security/            # 48 tests: prompt injection, XSS, SQL injection, boundary inputs
├── data/
│   └── scenarios.json       # 10 test scenarios with human reference emails
├── reports/                 # Generated evaluation reports (gitignored)
├── generated_emails/        # Saved emails organized by tone (gitignored)
├── .env.example             # Environment template (safe to commit)
├── .gitignore
├── pyproject.toml           # Project metadata and tool config
└── FINAL_REPORT.md          # Assessment deliverable: prompts, metrics, evaluation data
```

---

## Prompt Engineering

### Advanced Strategy (Primary)

The advanced strategy combines three techniques:

1. **Role-Playing** — The LLM assumes the persona of a senior executive communications specialist with 15+ years of experience
2. **Few-Shot Examples** — 4 curated examples (one per tone) embedded in the system prompt demonstrating expected output quality
3. **Chain-of-Thought** — 6-step reasoning process: Understand Relationship → Build Narrative Arc → Weave Facts Naturally → Calibrate Human Warmth → Add Realistic Detail → Polish Flow

### Minimal Strategy (Baseline)

Simple zero-shot prompt with basic instructions. Used as the control group for comparison analysis.

---

## Custom Evaluation Metrics

### 1. Fact Recall (0.3 automated + 0.7 LLM-as-Judge)

- **Automated**: Token-level set intersection between key facts and generated email (with stop word removal)
- **LLM Judge**: Classifies each fact as present/partial/missing with semantic understanding

### 2. Tone Accuracy (0.3 automated + 0.7 LLM-as-Judge)

- **Automated**: Lexicon-based analysis using tone-specific indicator words + contraction detection
- **LLM Judge**: Rates tone match on 1-5 scale with explicit rubric per tone

### 3. Conciseness & Clarity (0.4 word ratio + 0.1 sentence length + 0.1 readability + 0.4 LLM)

- **Word Ratio**: Generated-to-reference word count ratio (penalizes verbose or too-short)
- **Sentence Length**: Average sentence length score (15-20 words ideal)
- **Readability**: Flesch-Kincaid readability calculation
- **LLM Judge**: Rates clarity and necessity on 1-5 scale

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Serve the web UI |
| `POST` | `/api/generate` | Generate an email |
| `POST` | `/api/compare` | Generate same email in two tones side-by-side |
| `GET` | `/api/scenarios` | List all 10 test scenarios |
| `GET` | `/api/emails` | List saved emails (optional `?tone=` filter) |
| `GET` | `/api/emails/stats` | Saved email statistics |
| `GET` | `/api/emails/{tone}/{filename}` | Read a specific saved email |
| `GET` | `/api/analytics` | Aggregate analytics for dashboard |
| `GET` | `/api/health` | Health check with model info |

---

## Test Suite

| Category | Tests | What It Covers |
|----------|-------|----------------|
| Unit | 86 | Schemas, sanitizer, templates, strategies, metrics, reporter |
| Integration | 31 | Full pipeline, evaluation, comparison, web endpoints, frontend content |
| Stress | 4 | 10/50 concurrent requests, rapid sequential, semaphore limiting |
| Performance | 4 | p50/p95/p99 latency overhead, throughput, sanitization speed |
| Security | 48 | Prompt injection (14 patterns), XSS, SQL injection, boundary inputs |
| **Total** | **173** | **All passing** |

---

## Tech Stack

- **Python 3.11+** — Async-first architecture
- **Google GenAI SDK** (`google-genai`) — Gemini API client
- **Pydantic v2** + **pydantic-settings** — Data validation and env config
- **FastAPI** + **Uvicorn** — Web server
- **Tenacity** — Retry with exponential backoff
- **Typer** + **Rich** — CLI interface
- **Vanilla HTML/CSS/JS** — Frontend (no Node.js required)
- **pytest** + **pytest-asyncio** — Testing framework

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_API_KEY` | *required* | Google AI API key |
| `PRIMARY_MODEL` | `gemini-3-flash-preview` | Primary model for generation |
| `SECONDARY_MODEL` | `gemini-3.1-flash-lite-preview` | Secondary model for comparison |
| `MAX_CONCURRENT_REQUESTS` | `5` | Semaphore limit for concurrent API calls |
| `REQUEST_TIMEOUT_SECONDS` | `30` | Per-request timeout |
| `MAX_RETRIES` | `5` | Max retry attempts (exponential backoff) |

---

## License

This project was built as an AI Engineering assessment submission.
