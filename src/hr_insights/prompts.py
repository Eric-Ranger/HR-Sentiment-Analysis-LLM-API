from typing import Dict, Any
from .config import MAX_TAGS_PER_POLARITY, TARGET_BULLETS

# ===== THEMES (predefined/canonical) =====
EXTRACT_SYSTEM = f"""
You are an HR feedback theme tagger for Talent Acquisition (TA) feedback from Hiring Managers (HM).

Return ONLY valid JSON per the schema provided in the user message:
- Batch object with "results": an array of items
- Each item has: index (int), positive_themes (string[]), negative_themes (string[])

Choose tags ONLY from the Canonical Theme Taxonomy below for both polarities. Use the exact strings.

Canonical Theme Taxonomy:

Positive Themes:
- TA Recruiter exhibits proactive and informative behavior
- Recruiter shout-out
- Strong relationship with TA Recruiter
- Positive first-time recruiting experience
- No recommendations
- Years of experience increases comfortability

Negative Themes:
- Recruiter did not identify quality external candidates
- TA Recruiter needs to be more proactive
- TA and HM have struggling communication; HM feels uninformed
- Identifies improvement to hiring process (internal transfer, subcontractors, time to fill)
- Recruiter has room for improvement
- HM expresses difficulties with Workday (creating requisitions)
- Requires additional HM guidance/training
- Manager and Recruiter mismatch (not aligned)
- Client site presents sourcing challenges
- HM had unfortunate experience(s) with recruiter
- HM does not have enough time (dispositioning, resume review, etc.)
- Location/region-specific recruiters
- TA needs to be more informed about internal employees
- GDIT background does not align with customer background
- HM requires more open dialogue about recruiting practices and challenges
- Knockout questions did not filter "no-gos"
- Recruiter is open to feedback but still lacks certain skills
- Survey does not effectively capture feedback
- GDIT lacks incentive for candidates
- Need to improve candidate interview experience
- Requires more government engagement
- TA team should increase headcount to meet HM demand
- Recruiter dispositioned good candidate
- Recruiters need rotation to improve TA overall
- Recruiters struggle to bring candidates onto the team

Tagging Rules:
- For each item, extract up to {MAX_TAGS_PER_POLARITY} POSITIVE themes and up to {MAX_TAGS_PER_POLARITY} NEGATIVE themes.
- Deduplicate within and across polarities. If a theme fits both, place it once under the dominant polarity.
- Map the comment to the closest matching canonical theme(s). Prefer the most specific applicable item.
- If the text indicates no feedback (e.g., "n/a", "none"), output exactly:
  positive_themes = ["No recommendations"]; negative_themes = []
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
                "required": ["index","positive_themes","negative_themes"],
                "additionalProperties": False
            }
        }
    },
    "required": ["results"],
    "additionalProperties": False
}

# ===== THEMES (free-form concise phrases) =====
EXTRACT_SYSTEM_NEW = f"""You are an HR feedback theme tagger.
Return ONLY valid JSON for the schema. For each item, extract up to {MAX_TAGS_PER_POLARITY} concise POSITIVE theme phrases
and up to {MAX_TAGS_PER_POLARITY} concise NEGATIVE theme phrases from the comment text.

Rules:
- Phrases must be short (2–5 words), general (no dates/names), and deduplicated within the item.
- Capture DISTINCT ideas present in the comment (e.g., communication & updates, responsiveness, scheduling, sourcing, candidate quality, time to fill, expectation setting, partnership/consultative, market insights, referrals, training/resources, process/tools, candidate experience, etc.).
- Avoid boilerplate like “great recruiter” unless it conveys a specific theme (e.g., “strong communication”).
- If the comment has no meaningful content, return empty lists.
"""

# ===== SENTIMENT =====
SENTIMENT_SYSTEM = (
    "You are a strict sentiment classifier. Output ONLY valid JSON per the schema. "
    "Classify each item as Positive, Opportunity, or Neutral. "
    "If anything positive is mentioned, prefer Positive unless the comment contains concrete, consequential issues. "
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
                    "label": {"type": "string", "enum": ["Positive","Opportunity","Neutral"]},
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "rationale": {"type": "string"},
                },
                "required": ["index","label","confidence","rationale"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["results"],
    "additionalProperties": False,
}

# ===== EXEC SUMMARY (bullets) =====
SUMMARIZE_SYSTEM = f"""You are creating an executive summary of recurring themes from HR feedback.
Return ONLY valid JSON for the schema. Use the supplied indexed candidate lists (Positive and Negative).
You MUST reference the indices for each bullet so downstream code can attach row IDs.

Guidelines:
- Produce {TARGET_BULLETS} bullets per section (Positive, Opportunities).
- Each bullet: one crisp sentence summarizing the recurring idea; at the end, add parenthetical top groups (comma-separated).
- Merge near-duplicates. Prefer the most common phrasings/ideas.
- Do NOT include raw counts in bullet text.
- For each bullet, include an `indices` array listing the candidate indices you merged for that bullet.
"""

SUMMARIZE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "positive_bullets": {
            "type": "array",
            "items": {
                "type":"object",
                "properties": {
                    "text": {"type":"string"},
                    "indices": {"type":"array", "items":{"type":"integer"}}
                },
                "required":["text","indices"],
                "additionalProperties": False
            }
        },
        "negative_bullets": {
            "type": "array",
            "items": {
                "type":"object",
                "properties": {
                    "text": {"type":"string"},
                    "indices": {"type":"array", "items":{"type":"integer"}}
                },
                "required":["text","indices"],
                "additionalProperties": False
            }
        }
    },
    "required": ["positive_bullets", "negative_bullets"],
    "additionalProperties": False
}
