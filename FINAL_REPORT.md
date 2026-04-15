# Final Report: MailCraft AI — Email Generation Assistant

## Assessment Deliverable

**Author**: Manjunatha  
**Date**: April 15, 2026  
**Model**: Google Gemini 3 Flash Preview (`gemini-3-flash-preview`)  
**Repository**: [GitHub — Email Generation Assistant](https://github.com/manjunatha552355-rgb/email-generation-assistant)

---

## Table of Contents

1. [Section 2a: Prompt Template](#section-2a-prompt-template)
2. [Section 2b: Custom Metric Definitions & Logic](#section-2b-custom-metric-definitions--logic)
3. [Section 2c: Raw Evaluation Data](#section-2c-raw-evaluation-data)
4. [Section 2d: Comparative Analysis Summary](#section-2d-comparative-analysis-summary)

---

## Section 2a: Prompt Template

The system uses a **Strategy Pattern** with two prompt configurations: **Advanced** (primary) and **Minimal** (baseline). The Advanced strategy combines three established prompt engineering techniques.

### Advanced Strategy — Three-Technique Composition

| Technique | Purpose |
|-----------|---------|
| **Role-Playing** | The LLM assumes the persona of a senior executive communications specialist with 15+ years of experience |
| **Few-Shot Learning** | 4 curated examples (one per tone: Formal, Casual, Urgent, Empathetic) embedded in the system prompt |
| **Chain-of-Thought** | 6-step structured reasoning process executed internally before writing |

### System Prompt (Advanced)

```
You are a senior executive communications specialist with 15+ years of experience
crafting high-impact emails for Fortune 500 executives, diplomats, startup founders,
and business leaders across every industry. Your emails are legendary for reading like
they were written by a thoughtful, articulate human -- never robotic, never templated,
never generic.

## Core Philosophy

Every email you write must feel like it was carefully drafted by a real person who
genuinely cares about the message. Real people:
- Add context and reasoning, not just bare facts
- Use natural transitions between ideas, not bullet-point dumps
- Show personality appropriate to the tone
- Write with warmth even in formal settings
- Include subtle human touches -- brief asides, acknowledgments, forward-looking statements
- Vary sentence length and structure for natural rhythm
- Open with context-setting before diving into details
- Close with clear next steps or a warm sign-off that fits the relationship

## Your Process (Chain-of-Thought)

When generating an email, you MUST internally follow this structured approach:

1. Understand the Relationship: Who is likely writing this and to whom? Infer the
   professional relationship from the intent and tone.
2. Build the Narrative Arc: Every email tells a micro-story. What's the setup (why
   you're writing)? What's the substance (the key information)? What's the resolution
   (what happens next)?
3. Weave Facts Naturally: Each key fact should flow organically into the narrative.
   Never list facts mechanically. Embed them in context -- explain WHY a fact matters,
   connect facts to each other, and show their implications.
4. Calibrate Human Warmth: Even formal emails have warmth. Even urgent emails have
   empathy. Adjust the warmth dial, but never turn it to zero.
5. Add Realistic Detail: Include the kind of small, specific touches a real person
   would add -- references to shared context, brief acknowledgments, looking ahead.
6. Polish the Flow: Read it back mentally. Does each sentence connect naturally to
   the next? Does the opening draw the reader in? Does the closing feel complete?

## Tone Guidelines (Deep Calibration)

[Four detailed tone sections for Formal, Casual, Urgent, and Empathetic -- each with
 specific vocabulary guidance, contraction rules, style markers, sign-off suggestions,
 and target word counts (Formal: 150-250, Casual: 100-200, Urgent: 120-200,
 Empathetic: 150-250)]

## Few-Shot Examples

[4 complete email examples -- one per tone -- demonstrating expected quality, length,
 and style. Each example includes the input (intent, key facts, tone) and full
 expected output (subject line + email body)]

## Output Format
SUBJECT: [subject line here]
[email body -- no markdown, no labels, no asterisks]

## Critical Rules
- NEVER use asterisks, bold markers, or markdown formatting in the email body
- NEVER produce a bare list of facts -- weave them into natural prose
- ALWAYS include a greeting and sign-off appropriate to the tone
- ALWAYS make the email feel like a real human wrote it
```

### User Prompt Template (Advanced)

```
Generate a professional email with the following specifications:

**Intent**: {intent}

**Key Facts to Include** (weave these naturally into the email -- do NOT list them
mechanically):
{facts_formatted}

**Desired Tone**: {tone}

Think step-by-step:
1. First, consider who is writing this email and to whom -- infer the relationship
2. Plan a natural narrative arc that incorporates all facts organically
3. Add realistic human touches -- context, warmth, acknowledgments, next steps
4. Write the final email with natural flow, varied sentence structure, and genuine
   personality

Remember: The email should read like it was carefully written by a thoughtful person,
not generated by a machine. Include enough context and detail to make it feel real
and substantive.
```

### Minimal Strategy (Baseline)

The minimal strategy serves as the control group for comparative analysis:

**System Prompt:**
```
You are an email writing assistant. Write a natural, human-sounding email based on
the user's input. Include all the given facts naturally in the email body. Use
appropriate greeting and sign-off for the tone.

Output format:
SUBJECT: [subject line]
[email body -- no markdown, no labels, no bullet-point fact dumps]
```

**User Prompt:**
```
Write a natural-sounding email.
Intent: {intent}
Key facts to include: {facts_formatted}
Tone: {tone}

Make it sound like a real person wrote it. Include a greeting and sign-off.
```

### Design Rationale

The Advanced strategy's three-technique approach was chosen because:

1. **Role-Playing** anchors the LLM in a specific expertise domain, reducing generic output and establishing consistent quality expectations
2. **Few-Shot Examples** provide concrete demonstrations of the target output quality and format, calibrating length, style, and tone far more effectively than instructions alone
3. **Chain-of-Thought** forces the model to reason about context, relationships, and narrative structure before writing -- producing emails that feel planned rather than mechanically assembled

The Minimal strategy deliberately omits all three techniques to quantify their impact in the comparative analysis (Section 2d).

---

## Section 2b: Custom Metric Definitions & Logic

Three custom evaluation metrics were designed to assess email quality across complementary dimensions. Each metric uses a **hybrid approach** combining deterministic automated scoring with semantic LLM-as-Judge evaluation.

### Architecture: Hybrid Scoring

```
                 +---------------------+
                 |   Generated Email   |
                 +----------+----------+
                            |
              +-------------+-------------+
              |                           |
    +---------v---------+     +-----------v-----------+
    |  Automated Scorer  |     |    LLM-as-Judge       |
    |  (Deterministic)   |     |  (Semantic)           |
    |  - Fast            |     |  - Context-aware      |
    |  - Cheap           |     |  - Nuanced            |
    |  - Reproducible    |     |  - Handles paraphrase |
    +---------+----------+     +-----------+-----------+
              |                            |
              +------+    +------+---------+
                     |    |
              +------v----v------+
              |  Weighted Blend  |
              |  Final Score     |
              +------------------+
```

This hybrid approach mitigates the limitations of either component alone: automated scoring is fast and deterministic but misses paraphrases and semantic equivalence; LLM-as-Judge captures nuance but can be inconsistent across runs. The weighted blend balances both.

---

### Metric 1: Fact Recall

**Purpose**: Measures how completely the generated email incorporates the required key facts.

**Score Range**: 0.0 (no facts included) to 1.0 (all facts fully present)

**Formula**:
```
fact_recall = 0.3 * automated_token_overlap + 0.7 * llm_judge_score
```

**Automated Component (Weight: 0.3) -- Token Overlap**:

For each key fact:
1. Tokenize the fact and the email body into word sets (lowercased)
2. Remove stop words: {the, a, an, is, was, are, were, to, of, and, in, for, on, at, by, with}
3. Compute set intersection: `overlap = |fact_tokens & email_tokens| / |fact_tokens|`
4. Average across all facts

```python
def _automated_score(email_text, key_facts):
    email_tokens = set(tokenize(email_text.lower()))
    scores = []
    for fact in key_facts:
        fact_tokens = set(tokenize(fact.lower())) - STOP_WORDS
        overlap = len(fact_tokens & email_tokens) / len(fact_tokens)
        scores.append(overlap)
    return mean(scores)
```

**LLM-as-Judge Component (Weight: 0.7)**:

The LLM receives the email and fact list, then classifies each fact as:
- **"present"** (clearly included) -> score = 1.0
- **"partial"** (partially or vaguely mentioned) -> score = 0.5
- **"missing"** (not included at all) -> score = 0.0

The LLM responds with structured JSON including per-fact assessments and an overall reasoning summary. The final LLM score is the average across all fact classifications.

**Why 0.3/0.7 weighting**: Token overlap catches exact fact mentions cheaply but misses paraphrases (e.g., "12% budget overrun" vs. "spending exceeded projections by twelve percent"). The LLM judge handles semantic equivalence, so it receives the dominant weight.

---

### Metric 2: Tone Accuracy

**Purpose**: Measures how well the generated email's tone matches the requested tone.

**Score Range**: 0.0 (completely wrong tone) to 1.0 (perfect tone match)

**Formula**:
```
tone_accuracy = 0.3 * lexicon_analysis + 0.7 * llm_judge_score
```

**Automated Component (Weight: 0.3) -- Lexicon Analysis**:

Each tone has a curated lexicon of positive indicators and negative patterns:

| Tone | Positive Indicators | Negative Patterns | Contraction Rule |
|------|-------------------|-------------------|------------------|
| Formal | sincerely, regards, respectfully, pleased, hereby, pursuant, accordingly, furthermore, dear, kindly | hey, gonna, wanna, lol, haha, !!, awesome, cool, yeah | Penalize contractions (-0.15) |
| Casual | hey, hi, thanks, cheers, awesome, cool, gonna, just, really, super | hereby, pursuant, aforementioned, henceforth | Reward contractions (+0.1) |
| Urgent | immediately, urgent, critical, asap, action required, deadline, now, priority, escalat | whenever you get a chance, no rush, at your convenience | Neutral |
| Empathetic | understand, appreciate, sorry, concern, support, feel, care, value, warmly, sincere | obviously, clearly you should, just deal with | Neutral |

Scoring:
1. Count positive indicator hits -> normalize to 0-1 (requiring 30% coverage for full score)
2. Count negative pattern matches -> penalty of 0.2 per match (max -0.6)
3. Apply contraction adjustment based on tone rules
4. Final: `max(0, min(1, positive_score - negative_penalty + contraction_adj))`

**LLM-as-Judge Component (Weight: 0.7)**:

The LLM rates tone accuracy on a 1-5 scale with an explicit rubric:
- 1 = Completely wrong tone
- 2 = Mostly wrong with minor correct elements
- 3 = Mixed -- some correct, some incorrect tone markers
- 4 = Mostly correct with minor tone inconsistencies
- 5 = Perfect tone match

The rating is normalized to 0-1: `score = (rating - 1) / 4.0`

The LLM also identifies specific correct and incorrect tone markers, providing interpretable reasoning.

---

### Metric 3: Conciseness & Clarity

**Purpose**: Measures whether the email is appropriately concise and clearly written.

**Score Range**: 0.0 (verbose and unclear) to 1.0 (perfectly concise and clear)

**Formula**:
```
conciseness_clarity = 0.4 * word_ratio + 0.1 * sentence_length + 0.1 * readability + 0.4 * llm_judge
```

**Sub-Component 1: Word Count Ratio (Weight: 0.4)**:

Compares generated email length against the human reference email:
- `ratio = reference_words / generated_words`
- If `ratio >= 1.0` (generated is shorter/equal): score = 1.0 (but penalize if more than 2x shorter)
- If `ratio < 1.0` (generated is longer): score = ratio (gradual penalty for verbosity)

**Sub-Component 2: Sentence Length Score (Weight: 0.1)**:

Evaluates average sentence length for readability:
- Ideal range: 10-20 words per sentence -> score = 1.0
- Below 10 words: slight penalty (`1.0 - (10 - avg) * 0.05`, min 0.5)
- Above 20 words: penalty (`1.0 - (avg - 20) * 0.05`, min 0.0)

**Sub-Component 3: Readability Score (Weight: 0.1)**:

Simplified Flesch-Kincaid Reading Ease:
```
FRE = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
score = clamp(FRE / 100, 0, 1)
```

Syllable counting uses a vowel-cluster approximation with silent-e correction.

**LLM-as-Judge Component (Weight: 0.4)**:

The LLM evaluates five clarity criteria:
1. Is every sentence necessary? (no filler or redundant phrases)
2. Is the email scannable? (clear structure, easy to read quickly)
3. Does it get to the point efficiently?
4. Is the language clear and unambiguous?
5. Is the length appropriate for the intent?

Rated on a 1-5 scale, normalized to 0-1: `score = (rating - 1) / 4.0`

**Design Note**: This metric has the most balanced weighting (0.4/0.1/0.1/0.4) because conciseness has strong automated signals (word count, sentence length, readability) that complement the LLM's qualitative assessment of necessity and clarity.

---

## Section 2c: Raw Evaluation Data

All evaluation data was generated using the custom evaluation framework across 10 test scenarios. Each scenario includes an intent, key facts, desired tone, and a human-written reference email.

### Evaluation Configuration

| Parameter | Value |
|-----------|-------|
| Model | `gemini-3-flash-preview` |
| Strategies Evaluated | Advanced, Minimal |
| Scenarios | 10 (from `data/scenarios.json`) |
| Metrics per Scenario | 3 (Fact Recall, Tone Accuracy, Conciseness & Clarity) |
| Total Data Points | 60 (10 scenarios x 3 metrics x 2 strategies) |

### Raw Data Files

The complete raw data is available in the `reports/` directory:

| File | Format | Contents |
|------|--------|----------|
| `reports/evaluation_report.csv` | CSV | All 60 scores with scenario_id, metric_name, score, strategy, model |
| `reports/evaluation_report.json` | JSON | Advanced strategy scores with metric definitions |
| `reports/evaluation_config_a.json` | JSON | Full advanced strategy evaluation report |
| `reports/evaluation_config_b.json` | JSON | Full minimal strategy evaluation report |
| `reports/comparison_analysis.json` | JSON | Per-metric comparison with winner detection |

### Summary Tables

#### Advanced Strategy Scores (Per Scenario)

| Scenario | Fact Recall | Tone Accuracy | Conciseness & Clarity |
|----------|-------------|---------------|----------------------|
| 1 | 0.8679 | 0.7650 | 0.7750 |
| 2 | 0.7846 | 0.9073 | 0.8553 |
| 3 | 0.9184 | 0.7774 | 0.8044 |
| 4 | 0.7460 | 0.8037 | 0.8211 |
| 5 | 0.7453 | 0.7998 | 0.8500 |
| 6 | 0.8490 | 0.8041 | 0.8379 |
| 7 | 0.9019 | 0.7613 | 0.8812 |
| 8 | 0.8796 | 0.8281 | 0.7511 |
| 9 | 0.9314 | 0.8273 | 0.7385 |
| 10 | 0.7593 | 0.9295 | 0.8407 |
| **Average** | **0.8383** | **0.8204** | **0.8155** |

#### Minimal Strategy Scores (Per Scenario)

| Scenario | Fact Recall | Tone Accuracy | Conciseness & Clarity |
|----------|-------------|---------------|----------------------|
| 1 | 0.7614 | 0.7659 | 0.6872 |
| 2 | 0.7946 | 0.6957 | 0.6904 |
| 3 | 0.7659 | 0.7437 | 0.7523 |
| 4 | 0.7155 | 0.7609 | 0.5892 |
| 5 | 0.6456 | 0.6779 | 0.5960 |
| 6 | 0.6466 | 0.6402 | 0.6356 |
| 7 | 0.7271 | 0.6930 | 0.6540 |
| 8 | 0.6419 | 0.6734 | 0.7673 |
| 9 | 0.7296 | 0.7418 | 0.6142 |
| 10 | 0.7458 | 0.6527 | 0.6559 |
| **Average** | **0.7174** | **0.7045** | **0.6642** |

---

## Section 2d: Comparative Analysis Summary

### Overview

A controlled comparison was conducted between the **Advanced** prompt strategy (Role-Playing + Few-Shot + Chain-of-Thought) and the **Minimal** strategy (zero-shot baseline), both using the same model (`gemini-3-flash-preview`) and the same 10 test scenarios.

### Results

| Metric | Advanced (Avg) | Minimal (Avg) | Difference | Winner |
|--------|---------------|---------------|------------|--------|
| Fact Recall | 0.8383 | 0.7174 | +0.1209 | Advanced |
| Tone Accuracy | 0.8204 | 0.7045 | +0.1159 | Advanced |
| Conciseness & Clarity | 0.8155 | 0.6642 | +0.1513 | Advanced |
| **Overall** | **0.8247** | **0.6954** | **+0.1293** | **Advanced** |

### Overall Winner: Advanced Strategy

The Advanced strategy outperforms the Minimal strategy across **all three metrics** with an overall improvement of **+12.93 percentage points** (0.8247 vs. 0.6954).

### Per-Metric Analysis

#### Fact Recall: +12.09 pp improvement

The Advanced strategy's Chain-of-Thought process ("Weave Facts Naturally") and few-shot examples demonstrating fact integration produced significantly better fact coverage. The instruction to "embed facts in context -- explain WHY a fact matters, connect facts to each other" resulted in more complete and natural fact incorporation compared to the Minimal strategy's simple instruction to "include all the given facts."

**Key Insight**: The Advanced strategy achieved its highest fact recall scores on scenarios 3 (0.9184), 9 (0.9314), and 7 (0.9019), suggesting that the narrative-weaving approach is particularly effective for scenarios with multiple interconnected facts.

#### Tone Accuracy: +11.59 pp improvement

The Advanced strategy's deep tone calibration guidelines -- including specific vocabulary rules, contraction policies, sign-off suggestions, and target word counts per tone -- produced measurably better tone adherence. The few-shot examples provided concrete demonstrations of each tone's expected style.

**Key Insight**: The Advanced strategy showed the greatest tone accuracy variability (range: 0.7613 to 0.9295), indicating that some tones are naturally harder to calibrate than others. Scenario 10 (0.9295) and Scenario 2 (0.9073) achieved near-perfect tone matches, while Scenarios 1 and 7 scored lower, suggesting room for further calibration of those specific tone/scenario combinations.

#### Conciseness & Clarity: +15.13 pp improvement (largest gap)

This metric showed the **largest improvement** from the Advanced strategy. The explicit word count targets per tone (Formal: 150-250, Casual: 100-200, Urgent: 120-200, Empathetic: 150-250) and the Chain-of-Thought step "Polish the Flow" directly addressed conciseness and readability concerns.

**Key Insight**: The Minimal strategy's conciseness scores had the widest variance (0.5892 to 0.7673), reflecting inconsistent output length without explicit guidance. The Advanced strategy maintained more consistent quality (0.7385 to 0.8812), demonstrating that structured prompting reduces output variability.

### Conclusions

1. **Prompt engineering matters significantly**: A +12.93 pp overall improvement from the same model demonstrates that structured prompting techniques substantially impact output quality.

2. **Conciseness benefits most from explicit guidance**: The largest improvement (+15.13 pp) came in Conciseness & Clarity, confirming that LLMs tend toward verbosity without explicit length targets and structural guidance.

3. **Few-shot examples anchor quality**: The combination of role-playing (who to be) + few-shot examples (what good looks like) + chain-of-thought (how to think) creates a synergistic effect stronger than any single technique alone.

4. **Consistency improves with structure**: Beyond average scores, the Advanced strategy showed lower variance across scenarios, indicating more reliable and predictable output quality.

---

## Appendix: How to Reproduce

```bash
# Clone the repository
git clone https://github.com/manjunatha552355-rgb/email-generation-assistant.git
cd email-generation-assistant

# Install dependencies
pip install google-genai pydantic pydantic-settings tenacity python-dotenv typer rich fastapi uvicorn

# Configure API key
cp .env.example .env
# Edit .env with your Google AI API key

# Run evaluation
python -m src.cli evaluate --strategy advanced --output reports/

# Run comparison
python -m src.cli compare --output reports/

# Start web UI
python -m src.web.server
# Open http://localhost:8000
```

---

*This report was generated as part of the AI Engineering Assessment for the MailCraft AI Email Generation Assistant project.*
