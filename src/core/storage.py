"""File-based storage for generated emails — organized by tone subfolder."""

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

STORAGE_ROOT = Path(__file__).resolve().parent.parent.parent / "generated_emails"


def _slugify(text: str, max_len: int = 50) -> str:
    """Convert text to a safe filename slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "_", text)
    text = re.sub(r"-+", "-", text)
    return text[:max_len].rstrip("_-")


def save_email(
    subject: str,
    body: str,
    intent: str,
    tone: str,
    strategy: str,
    model: str,
    latency_ms: float,
    input_tokens: int,
    output_tokens: int,
) -> Path:
    """Save a generated email to generated_emails/<tone>/<timestamp>_<slug>.txt

    Returns the path to the saved file.
    """
    now = datetime.now(timezone.utc)
    timestamp_prefix = now.strftime("%Y%m%d_%H%M%S")
    slug = _slugify(subject) or "untitled"
    filename = f"{timestamp_prefix}_{slug}.txt"

    tone_dir = STORAGE_ROOT / tone.lower()
    tone_dir.mkdir(parents=True, exist_ok=True)

    filepath = tone_dir / filename

    content_lines = [
        f"Subject: {subject}",
        f"Date: {now.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"Tone: {tone}",
        f"Strategy: {strategy}",
        f"Model: {model}",
        f"Latency: {latency_ms}ms",
        f"Tokens: {input_tokens} in / {output_tokens} out",
        f"Intent: {intent}",
        "",
        "=" * 60,
        "",
        body,
    ]

    filepath.write_text("\n".join(content_lines), encoding="utf-8")
    logger.info("Saved email to %s", filepath)

    # Also save a JSON sidecar for programmatic access
    meta_path = filepath.with_suffix(".json")
    meta = {
        "subject": subject,
        "body": body,
        "intent": intent,
        "tone": tone,
        "strategy": strategy,
        "model": model,
        "latency_ms": latency_ms,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "timestamp": now.isoformat(),
        "filename": filename,
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    return filepath


def list_emails(tone: str | None = None) -> list[dict]:
    """List all saved emails, optionally filtered by tone.

    Returns list of metadata dicts sorted by timestamp (newest first).
    """
    results = []

    if not STORAGE_ROOT.exists():
        return results

    if tone:
        dirs = [STORAGE_ROOT / tone.lower()]
    else:
        dirs = [d for d in STORAGE_ROOT.iterdir() if d.is_dir()]

    for tone_dir in dirs:
        if not tone_dir.exists():
            continue
        for json_file in tone_dir.glob("*.json"):
            try:
                meta = json.loads(json_file.read_text(encoding="utf-8"))
                meta["tone_folder"] = tone_dir.name
                meta["file_path"] = str(json_file.with_suffix(".txt").name)
                results.append(meta)
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("Failed to read %s: %s", json_file, e)

    results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return results


def get_email(tone: str, filename: str) -> dict | None:
    """Read a single saved email by tone and filename."""
    json_path = STORAGE_ROOT / tone.lower() / Path(filename).with_suffix(".json")
    if not json_path.exists():
        return None
    try:
        return json.loads(json_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def get_stats() -> dict:
    """Return summary statistics about saved emails."""
    if not STORAGE_ROOT.exists():
        return {"total": 0, "by_tone": {}}

    by_tone = {}
    total = 0
    for tone_dir in sorted(STORAGE_ROOT.iterdir()):
        if tone_dir.is_dir():
            count = len(list(tone_dir.glob("*.txt")))
            by_tone[tone_dir.name] = count
            total += count

    return {"total": total, "by_tone": by_tone}
