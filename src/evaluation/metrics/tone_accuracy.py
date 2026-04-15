"""Metric 2: Tone Accuracy — measures if the email matches the requested tone."""

import json
import re
from src.evaluation.metrics.base import BaseMetric
from src.models.schemas import EvalScore


# Tone indicator lexicons for automated scoring
TONE_INDICATORS = {
    "formal": {
        "positive": [
            "sincerely", "regards", "respectfully", "pleased", "hereby",
            "pursuant", "accordingly", "furthermore", "dear", "kindly",
        ],
        "negative_patterns": [
            r"\b(hey|hi there|gonna|wanna|gotta|lol|haha)\b",
            r"!{2,}",
            r"\b(awesome|cool|yeah)\b",
        ],
        "contractions_penalty": True,
    },
    "casual": {
        "positive": [
            "hey", "hi", "thanks", "cheers", "awesome", "cool",
            "gonna", "just", "really", "super",
        ],
        "negative_patterns": [
            r"\b(hereby|pursuant|aforementioned|henceforth)\b",
        ],
        "contractions_penalty": False,  # Contractions are good in casual
    },
    "urgent": {
        "positive": [
            "immediately", "urgent", "critical", "asap", "action required",
            "deadline", "now", "priority", "escalat",
        ],
        "negative_patterns": [
            r"\b(whenever you get a chance|no rush|at your convenience)\b",
        ],
        "contractions_penalty": False,
    },
    "empathetic": {
        "positive": [
            "understand", "appreciate", "sorry", "concern", "support",
            "feel", "care", "value", "warmly", "sincere",
        ],
        "negative_patterns": [
            r"\b(obviously|clearly you should|just deal with)\b",
        ],
        "contractions_penalty": False,
    },
}


class ToneAccuracyMetric(BaseMetric):
    """Measures how well the email's tone matches the requested tone.

    Approach:
    - Automated: Lexicon-based tone indicator analysis + contraction detection
    - LLM-as-Judge: Semantic tone evaluation on a 1-5 scale
    - Final score: 0.3 * automated + 0.7 * LLM judge
    """

    @property
    def name(self) -> str:
        return "tone_accuracy"

    @property
    def description(self) -> str:
        return (
            "Measures alignment between requested tone and delivered tone. "
            "Score 1.0 = perfect tone match; 0.0 = completely wrong tone."
        )

    async def evaluate(
        self,
        scenario_id: int,
        generated_email: str,
        reference_email: str,
        intent: str,
        key_facts: list[str],
        tone: str,
    ) -> EvalScore:
        automated_score = self._automated_score(generated_email, tone)
        llm_score, reasoning = await self._llm_score(generated_email, tone)

        final_score = round(0.3 * automated_score + 0.7 * llm_score, 4)

        return EvalScore(
            scenario_id=scenario_id,
            metric_name=self.name,
            score=min(max(final_score, 0.0), 1.0),
            reasoning=f"Automated: {automated_score:.2f}, LLM: {llm_score:.2f}. {reasoning}",
        )

    def _automated_score(self, email_text: str, tone: str) -> float:
        """Lexicon-based tone analysis."""
        indicators = TONE_INDICATORS.get(tone, TONE_INDICATORS["formal"])
        text_lower = email_text.lower()

        # Count positive tone indicators
        positive_hits = sum(1 for word in indicators["positive"] if word in text_lower)
        positive_score = min(positive_hits / max(len(indicators["positive"]) * 0.3, 1), 1.0)

        # Check negative patterns
        negative_hits = sum(
            1 for pattern in indicators["negative_patterns"]
            if re.search(pattern, text_lower)
        )
        negative_penalty = min(negative_hits * 0.2, 0.6)

        # Contraction check (penalize contractions in formal, reward in casual)
        has_contractions = bool(re.search(r"\b\w+n't\b|\b\w+'re\b|\b\w+'ll\b|\b\w+'ve\b|\b\w+'s\b", text_lower))
        contraction_adj = 0.0
        if indicators["contractions_penalty"] and has_contractions:
            contraction_adj = -0.15
        elif not indicators["contractions_penalty"] and has_contractions and tone == "casual":
            contraction_adj = 0.1

        score = max(0.0, min(1.0, positive_score - negative_penalty + contraction_adj))
        return score

    async def _llm_score(self, email_text: str, tone: str) -> tuple[float, str]:
        """LLM-as-Judge evaluation of tone accuracy."""
        prompt = f"""Evaluate the tone of the following email against the requested tone.

## Requested Tone: {tone}

## Tone Criteria:
- Formal: Professional vocabulary, no contractions, respectful address, structured paragraphs
- Casual: Contractions, friendly language, conversational flow, relaxed greeting/closing
- Urgent: Action-oriented, specific deadlines, short sentences, clear call-to-action
- Empathetic: Acknowledges emotions, warm language, shows understanding, supportive

## Generated Email:
{email_text}

## Instructions:
Rate the tone accuracy on a scale of 1-5:
1 = Completely wrong tone
2 = Mostly wrong with minor correct elements
3 = Mixed — some correct, some incorrect tone markers
4 = Mostly correct with minor tone inconsistencies
5 = Perfect tone match

Respond with ONLY valid JSON:
{{
  "rating": <1-5>,
  "tone_markers_correct": ["list of correctly used tone markers"],
  "tone_markers_incorrect": ["list of tone violations"],
  "reasoning": "one sentence explanation"
}}"""

        try:
            response = await self._llm_judge(prompt)
            json_match = re.search(r"\{[\s\S]*\}", response)
            if not json_match:
                return 0.6, "LLM judge response was not valid JSON."

            data = json.loads(json_match.group())
            rating = data.get("rating", 3)
            rating = max(1, min(5, int(rating)))
            score = (rating - 1) / 4.0  # Normalize 1-5 to 0.0-1.0
            reasoning = data.get("reasoning", "")
            return score, reasoning

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
            return 0.6, f"LLM judge parsing error: {e}"
