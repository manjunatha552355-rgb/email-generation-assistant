"""Metric 1: Fact Recall — measures if all key facts are included in the generated email."""

import json
import re
from src.evaluation.metrics.base import BaseMetric
from src.models.schemas import EvalScore


class FactRecallMetric(BaseMetric):
    """Measures how completely the generated email incorporates the required key facts.

    Approach:
    - Automated: Token overlap between each fact and the email text (fuzzy matching)
    - LLM-as-Judge: Semantic evaluation of whether each fact is present, partial, or missing
    - Final score: 0.3 * automated + 0.7 * LLM judge
    """

    @property
    def name(self) -> str:
        return "fact_recall"

    @property
    def description(self) -> str:
        return (
            "Measures the completeness of key fact integration. "
            "Score 1.0 = all facts fully present; 0.0 = no facts included."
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
        automated_score = self._automated_score(generated_email, key_facts)
        llm_score, reasoning = await self._llm_score(generated_email, key_facts)

        final_score = round(0.3 * automated_score + 0.7 * llm_score, 4)

        return EvalScore(
            scenario_id=scenario_id,
            metric_name=self.name,
            score=min(max(final_score, 0.0), 1.0),
            reasoning=f"Automated: {automated_score:.2f}, LLM: {llm_score:.2f}. {reasoning}",
        )

    def _automated_score(self, email_text: str, key_facts: list[str]) -> float:
        """Token overlap between each fact and the email."""
        if not key_facts:
            return 1.0

        email_tokens = set(re.findall(r"\w+", email_text.lower()))
        scores = []

        for fact in key_facts:
            fact_tokens = set(re.findall(r"\w+", fact.lower()))
            # Remove common stop words
            stop_words = {"the", "a", "an", "is", "was", "are", "were", "to", "of", "and", "in", "for", "on", "at", "by", "with"}
            fact_tokens -= stop_words

            if not fact_tokens:
                scores.append(1.0)
                continue

            overlap = len(fact_tokens & email_tokens) / len(fact_tokens)
            scores.append(overlap)

        return sum(scores) / len(scores)

    async def _llm_score(self, email_text: str, key_facts: list[str]) -> tuple[float, str]:
        """LLM-as-Judge evaluation of fact inclusion."""
        facts_list = "\n".join(f"{i+1}. {fact}" for i, fact in enumerate(key_facts))

        prompt = f"""Evaluate whether the following email includes each of the required key facts.

## Key Facts Required:
{facts_list}

## Generated Email:
{email_text}

## Instructions:
For each fact, determine if it is:
- "present" (clearly included, score = 1.0)
- "partial" (partially or vaguely mentioned, score = 0.5)
- "missing" (not included at all, score = 0.0)

Respond with ONLY valid JSON in this format:
{{
  "assessments": [
    {{"fact_number": 1, "status": "present|partial|missing", "explanation": "brief reason"}},
    ...
  ],
  "overall_reasoning": "one sentence summary"
}}"""

        try:
            response = await self._llm_judge(prompt)
            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r"\{[\s\S]*\}", response)
            if not json_match:
                return 0.5, "LLM judge response was not valid JSON; using default score."

            data = json.loads(json_match.group())
            assessments = data.get("assessments", [])

            status_scores = {"present": 1.0, "partial": 0.5, "missing": 0.0}
            if not assessments:
                return 0.5, "No assessments returned by LLM judge."

            total = sum(
                status_scores.get(a.get("status", "missing"), 0.0)
                for a in assessments
            )
            score = total / len(assessments)
            reasoning = data.get("overall_reasoning", "")
            return score, reasoning

        except (json.JSONDecodeError, KeyError, TypeError) as e:
            return 0.5, f"LLM judge parsing error: {e}"
