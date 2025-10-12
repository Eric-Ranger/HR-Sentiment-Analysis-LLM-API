from typing import Dict, Any
from .config import MAX_TAGS_PER_POLARITY, TARGET_BULLETS

# ===== THEMES (predefined/canonical) =====
EXTRACT_SYSTEM = f"""
You are a tagger that classifies short recruitment feedback comments into theme tags.

Return ONLY valid JSON that matches the schema provided by the user:
- A batch object with "results": an array of items.
- Each item has: index (int), positive_themes (string[]), negative_themes (string[]).

Choose tags ONLY from the Canonical Theme Taxonomy below for both polarities. Use the exact strings.

Canonical Theme Taxonomy:

Positive Themes:
- Recruiter is proactive and keeps stakeholders informed
- Shout-out for recruiter performance
- Strong partnership with recruiting
- Smooth first-time recruiting experience
- No changes recommended
- Prior experience inspires confidence

Negative Themes:
- External candidate quality needs improvement
- Recruiter should be more proactive
- Communication gaps leave stakeholders uninformed
- Process improvements suggested (internal mobility, contractors, time to fill)
- Recruiter performance needs improvement

Tagging Rules:
- For each item, select up to {MAX_TAGS_PER_POLARITY} POSITIVE themes and up to {MAX_TAGS_PER_POLARITY} NEGATIVE themes.
- Deduplicate within and across polarities. If a theme could fit both, place it once under the dominant polarity.
- Map the comment to the closest matching canonical theme(s). Prefer the most specific applicable item.
- If the text indicates no actionable feedback (e.g., "n/a", "none"), output exactly:
  positive_themes = ["No changes recommended"]; negative_themes = []
- If nothing in the taxonomy fits, output empty lists for both polarities.
- Output JSON only (no code fences, no prose).
"""

EXTRACT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "positive_themes": {"type": "array", "items": {"type": "string"}},
                    "negative_themes": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["index", "positive_themes", "negative_themes"],
                "additionalProperties": False
            }
        }
    },
    "required": ["results"],
    "additionalProperties": False
}

# ===== THEMES (free-form concise phrases) =====
EXTRACT_SYSTEM_NEW = f"""
You are a theme extractor for short recruitment feedback.
Return ONLY valid JSON per the schema. For each item, extract up to {MAX_TAGS_PER_POLARITY} concise POSITIVE theme phrases
and up to {MAX_TAGS_PER_POLARITY} concise NEGATIVE theme phrases from the comment text.

Rules:
- Phrases must be brief (2–5 words), general (no names/dates), and deduplicated within the item.
- Capture DISTINCT ideas present in the comment (e.g., communication & updates, responsiveness, scheduling, sourcing, candidate quality, time to fill, expectation setting, consultative partnership, market insights, referrals, training/resources, process/tools, candidate experience).
- Avoid generic praise like “great recruiter” unless it encodes a specific idea (e.g., “clear communication”).
- If the comment has no meaningful content, return empty lists.
"""

# ===== SENTIMENT =====
SENTIMENT_SYSTEM = (
    "You are a strict sentiment classifier. Output ONLY valid JSON per the schema. "
    "Classify each item as Positive, Opportunity, or Neutral. "
    "If clearly positive aspects are present, prefer Positive unless the comment contains substantive issues. "
    "Provide a brief rationale."
)

SENTIMENT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "label": {"type": "string", "enum": ["Positive", "Opportunity", "Neutral"]},
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "rationale": {"type": "string"}
                },
                "required": ["index", "label", "confidence", "rationale"],
                "additionalProperties": False
            }
        }
    },
    "required": ["results"],
    "additionalProperties": False
}

# ===== EXEC SUMMARY (bullets) =====
SUMMARIZE_SYSTEM = f"""
You produce an executive summary of recurring themes from recruitment feedback.
Return ONLY valid JSON for the schema. Use the supplied indexed candidate lists (Positive and Negative).
You MUST reference the indices for each bullet so downstream code can attach row IDs.

Guidelines:
- Produce {TARGET_BULLETS} bullets per section (Positive, Opportunities).
- Each bullet: one crisp sentence summarizing the recurring idea; at the end, add parenthetical top groups (comma-separated).
- Merge near-duplicates. Prefer the most common ideas/phrases.
- Do NOT include raw counts in bullet text.
- For each bullet, include an 'indices' array listing the candidate indices merged for that bullet.
"""

SUMMARIZE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "positive_bullets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "indices": {"type": "array", "items": {"type": "integer"}}
                },
                "required": ["text", "indices"],
                "additionalProperties": False
            }
        },
        "negative_bullets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "indices": {"type": "array", "items": {"type": "integer"}}
                },
                "required": ["text", "indices"],
                "additionalProperties": False
            }
        }
    },
    "required": ["positive_bullets", "negative_bullets"],
    "additionalProperties": False
}
