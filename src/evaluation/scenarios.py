"""Scenario loader — reads test scenarios from the data directory."""

import json
from pathlib import Path
from dataclasses import dataclass


@dataclass
class Scenario:
    """A single test scenario with input and reference output."""

    id: int
    intent: str
    key_facts: list[str]
    tone: str
    reference_subject: str
    reference_body: str

    @property
    def reference_email(self) -> str:
        return f"SUBJECT: {self.reference_subject}\n\n{self.reference_body}"


def load_scenarios(path: str | Path | None = None) -> list[Scenario]:
    """Load test scenarios from JSON file.

    Args:
        path: Path to scenarios JSON. Defaults to data/scenarios.json.

    Returns:
        List of Scenario objects.
    """
    if path is None:
        path = Path(__file__).parent.parent.parent / "data" / "scenarios.json"
    else:
        path = Path(path)

    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    scenarios = []
    for item in raw:
        ref = item["reference_email"]
        scenarios.append(
            Scenario(
                id=item["id"],
                intent=item["intent"],
                key_facts=item["key_facts"],
                tone=item["tone"],
                reference_subject=ref["subject"],
                reference_body=ref["body"],
            )
        )

    return scenarios
