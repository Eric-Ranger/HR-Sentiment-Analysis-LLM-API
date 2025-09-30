from typing import List, Dict, Any
import pandas as pd
import json

from .config import BATCH_SIZE, TRUNCATE_CHARS, AZURE_OPENAI_DEPLOYMENT
from .llm_client import client, retry_llm, safe_load_json
from .prompts import SENTIMENT_SYSTEM, SENTIMENT_SCHEMA

def _clip(s: str) -> str:
    return s if len(s) <= TRUNCATE_CHARS else s[:TRUNCATE_CHARS] + "…"

def _make_user_content(items: List[str]) -> str:
    head = "Classify each item. Respond as JSON matching this schema:\n"
    head += json.dumps(SENTIMENT_SCHEMA, indent=2) + "\n\nItems:\n"
    lines = [f'{i}: "{_clip(t)}"' for i, t in enumerate(items)]
    return head + "\n".join(lines)

@retry_llm
def _classify_batch(texts: List[str]) -> List[Dict[str, Any]]:
    resp = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        temperature=0,
        top_p=1,
        max_tokens=1500,
        response_format={"type":"json_object"},
        messages=[
            {"role":"system","content": SENTIMENT_SYSTEM},
            {"role":"user","content": _make_user_content(texts)},
        ],
    )
    data = safe_load_json(resp.choices[0].message.content)
    out = [None]*len(texts)
    for item in data.get("results", []):
        i = item.get("index", -1)
        if isinstance(i, int) and 0 <= i < len(texts):
            out[i] = {
                "label": item.get("label", "Neutral"),
                "confidence": float(item.get("confidence", 0.5)),
                "rationale": item.get("rationale", ""),
            }
    for i in range(len(out)):
        if out[i] is None:
            out[i] = {"label":"Neutral","confidence":0.5,"rationale":"Fallback (empty or unparsable)."}
    return out

def analyze_sentiment_series(series: pd.Series, batch_size: int = BATCH_SIZE) -> List[Dict[str, Any]]:
    vals = series.fillna("").astype(str).tolist()
    results: List[Dict[str, Any]] = []
    for start in range(0, len(vals), batch_size):
        chunk = vals[start:start+batch_size]
        results.extend(_classify_batch(chunk))
    return results
