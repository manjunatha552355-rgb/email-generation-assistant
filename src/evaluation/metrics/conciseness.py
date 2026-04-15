"""Metric 3: Conciseness & Clarity — measures email quality, brevity, and readability."""

import json
import re
import math
from src.evaluation.metrics.base import BaseMetric
from src.models.schemas import EvalScore


class ConcisenessMetric(BaseMetric):
    """Measures conciseness, clarity, and readability of the generated email.

    Approach:
    - Automated: Word count ratio, sentence length, readability (Flesch-Kincaid)
    - LLM-as-Judge: Clarity and necessity evaluation
    - Final score: 0.4 * word_ratio + 0.1 * sentence_score + 0.1 * readability + 0.4 * LLM
    """

    @property
    def name(self) -> str:
        return "conciseness_clarity"

    @property
    def description(self) -> str:
        return (
            "Measures email conciseness and clarity. "
            "Score 1.0 = perfectly concise and clear; 0.0 = verbose and unclear."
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
        word_ratio = self._word_count_ratio(generated_email, reference_email)
        sentence_score = self._sentence_length_score(generated_email)
        readability = self._readability_score(generated_email)
        llm_score, reasoning = await self._llm_score(generated_email, intent)

        final_score = round(
            0.4 * word_ratio + 0.1 * sentence_score + 0.1 * readability + 0.4 * llm_score,
            4,
        )

        return EvalScore(
            scenario_id=scenario_id,
            metric_name=self.name,
            score=min(max(final_score, 0.0), 1.0),
            reasoning=(
                f"WordRatio: {word_ratio:.2f}, SentenceLen: {sentence_score:.2f}, "
                f"Readability: {readability:.2f}, LLM: {llm_score:.2f}. {reasoning}"
            ),
        )

    def _word_count_ratio(self, generated: str, reference: str) -> float:
        """Ratio of reference length to generated length (penalizes verbosity)."""
        gen_words = len(generated.split())
        ref_words = len(reference.split())

        if gen_words == 0:
            return 0.0
        if ref_words == 0:
            return 0.5

        ratio = ref_words / gen_words

        # Score: 1.0 if generated is same length or shorter than reference
        # Decreases as generated gets longer
        if ratio >= 1.0:
            # Generated is shorter or equal — good, but penalize if too short
            if ratio > 2.0:
                return max(0.3, 1.0 - (ratio - 2.0) * 0.3)
            return 1.0
        else:
            # Generated is longer — gradual penalty
            return max(0.0, ratio)

    def _sentence_length_score(self, text: str) -> float:
        """Score based on average sentence length (penalize >30 words)."""
        sentences = re.split(r"[.!?]+", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return 0.5

        avg_length = sum(len(s.split()) for s in sentences) / len(sentences)

        # Ideal: 10-20 words per sentence
        if 10 <= avg_length <= 20:
            return 1.0
        elif avg_length < 10:
            return max(0.5, 1.0 - (10 - avg_length) * 0.05)
        else:
            # Penalize long sentences
            return max(0.0, 1.0 - (avg_length - 20) * 0.05)

    def _readability_score(self, text: str) -> float:
        """Simplified Flesch-Kincaid readability, normalized to 0-1."""
        words = text.split()
        sentences = re.split(r"[.!?]+", text)
        sentences = [s for s in sentences if s.strip()]

        if not words or not sentences:
            return 0.5

        # Count syllables (rough approximation)
        total_syllables = sum(self._count_syllables(w) for w in words)
        num_words = len(words)
        num_sentences = len(sentences)

        # Flesch Reading Ease formula
        fre = (
            206.835
            - 1.015 * (num_words / num_sentences)
            - 84.6 * (total_syllables / num_words)
        )

        # Normalize: FRE ranges roughly 0-100, ideal for emails is 50-70
        # Map to 0-1 score
        normalized = max(0.0, min(1.0, fre / 100.0))
        return normalized

    @staticmethod
    def _count_syllables(word: str) -> int:
        """Rough syllable count for English words."""
        word = word.lower().strip(".,!?;:'\"()-")
        if not word:
            return 1

        vowels = "aeiouy"
        count = 0
        prev_vowel = False

        for char in word:
            is_vowel = char in vowels
            if is_vowel and not prev_vowel:
                count += 1
            prev_vowel = is_vowel

        # Handle silent e
        if word.endswith("e") and count > 1:
            count -= 1

        return max(1, count)

    async def _llm_score(self, email_text: str, intent: str) -> tuple[float, str]:
        """LLM-as-Judge evaluation of clarity and conciseness."""
        prompt = f"""Evaluate the clarity and conciseness of the following email.

## Email Intent: {intent}

## Generated Email:
{email_text}

## Evaluation Criteria:
1. Is every sentence necessary? (no filler or redundant phrases)
2. Is the email scannable? (clear structure, easy to read quickly)
3. Does it get to the point efficiently?
4. Is the language clear and unambiguous?
5. Is the length appropriate for the intent?

Rate on a scale of 1-5:
1 = Very verbose and unclear
2 = Somewhat verbose with clarity issues
3 = Acceptable but could be tighter
4 = Mostly concise and clear
5 = Perfectly concise and crystal clear

Respond with ONLY valid JSON:
{{
  "rating": <1-5>,
  "unnecessary_phrases": ["list any filler phrases found"],
  "clarity_issues": ["list any clarity problems"],
  "reasoning": "one sentence summary"
}}"""

        try:
            response = await self._llm_judge(prompt)
            json_match = re.search(r"\{[\s\S]*\}", response)
            if not json_match:
                return 0.6, "LLM judge response was not valid JSON."

            data = json.loads(json_match.group())
            rating = data.get("rating", 3)
            rating = max(1, min(5, int(rating)))
            score = (rating - 1) / 4.0
            reasoning = data.get("reasoning", "")
            return score, reasoning

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
            return 0.6, f"LLM judge parsing error: {e}"
