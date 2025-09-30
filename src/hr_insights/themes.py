import re, math, collections, json
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd

from .config import (
    BATCH_SIZE, TRUNCATE_CHARS,
    MAX_TAGS_PER_POLARITY, SELF_CONSISTENCY_SAMPLES,
    AZURE_OPENAI_DEPLOYMENT
)
from .llm_client import client, retry_llm, safe_load_json
from .prompts import EXTRACT_SYSTEM, EXTRACT_SYSTEM_NEW, EXTRACT_SCHEMA

def _clip(s: str) -> str:
    return s if len(s) <= TRUNCATE_CHARS else s[:TRUNCATE_CHARS] + "…"

def _make_extract_user_content(comments: List[str]) -> str:
    import json as _json
    head = "Classify each item. Respond as JSON matching this schema:\n"
    head += _json.dumps(EXTRACT_SCHEMA, indent=2) + "\n\nItems:\n"
    lines = [f'{i}: comment="{_clip(c)}"' for i, c in enumerate(comments)]
    return head + "\n".join(lines)

@retry_llm
def _extract_once(comments: List[str],
                  system_prompt: str,
                  temperature: float = 0.3,
                  top_p: float = 0.95) -> List[Dict[str, Any]]:
    resp = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        temperature=temperature,
        top_p=top_p,
        max_tokens=1800,
        response_format={"type":"json_object"},
        messages=[
            {"role":"system","content": system_prompt},
            {"role":"user","content": _make_extract_user_content(comments)},
        ],
    )
    data = safe_load_json(resp.choices[0].message.content)
    out = [None]*len(comments)
    for item in data.get("results", []):
        i = item.get("index", -1)
        if isinstance(i, int) and 0 <= i < len(comments):
            pos = (item.get("positive_themes") or [])
            neg = (item.get("negative_themes") or [])
            pos = list(dict.fromkeys([p.strip() for p in pos if p and p.strip()]))[:MAX_TAGS_PER_POLARITY]
            neg = list(dict.fromkeys([p.strip() for p in neg if p and p.strip()]))[:MAX_TAGS_PER_POLARITY]
            out[i] = {"positive_themes": pos, "negative_themes": neg}
    for i in range(len(out)):
        if out[i] is None:
            out[i] = {"positive_themes": [], "negative_themes": []}
    return out

def _merge_theme_items(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    pos = list(dict.fromkeys((a.get("positive_themes") or []) + (b.get("positive_themes") or [])))[:MAX_TAGS_PER_POLARITY]
    neg = list(dict.fromkeys((a.get("negative_themes") or []) + (b.get("negative_themes") or [])))[:MAX_TAGS_PER_POLARITY]
    return {"positive_themes": pos, "negative_themes": neg}

def _extract_batch_multi(comments: List[str], system_prompt: str, samples: int = SELF_CONSISTENCY_SAMPLES) -> List[Dict[str, Any]]:
    passes: List[List[Dict[str, Any]]] = []
    base_temp = 0.3
    for s in range(max(1, samples)):
        t = min(0.6, base_temp + 0.1 * s)
        passes.append(_extract_once(comments, system_prompt=system_prompt, temperature=t, top_p=0.95))
    merged = [{"positive_themes": [], "negative_themes": []} for _ in range(len(comments))]
    for p in passes:
        for i, item in enumerate(p):
            merged[i] = _merge_theme_items(merged[i], item)
    return merged

def extract_predefined_themes(df: pd.DataFrame, text_col: str, batch_size: int=BATCH_SIZE) -> List[Dict[str, Any]]:
    comments = df[text_col].fillna("").astype(str).tolist()
    results: List[Dict[str, Any]] = []
    for start in range(0, len(comments), batch_size):
        chunk = comments[start:start+batch_size]
        results.extend(_extract_batch_multi(chunk, system_prompt=EXTRACT_SYSTEM, samples=SELF_CONSISTENCY_SAMPLES))
    return results

def extract_new_themes(df: pd.DataFrame, text_col: str, batch_size: int=BATCH_SIZE) -> List[Dict[str, Any]]:
    comments = df[text_col].fillna("").astype(str).tolist()
    results: List[Dict[str, Any]] = []
    for start in range(0, len(comments), batch_size):
        chunk = comments[start:start+batch_size]
        results.extend(_extract_batch_multi(chunk, system_prompt=EXTRACT_SYSTEM_NEW, samples=SELF_CONSISTENCY_SAMPLES))
    return results

# ---------- Canonicalization / counts ----------
STOPWORDS = {
    "the","a","an","and","or","to","of","for","in","on","with","at","by","from",
    "more","most","very","much","many","some","any","all","overall","general",
    "good","great","bad","poor","better","worse","improved","improvement",
    "positive","negative","issue","issues","concern","concerns","problem","problems",
    "team","teams","ta","recruiter","recruiters","manager","managers","candidate","candidates"
}

def normalize_phrase(p: str) -> str:
    p = p.strip().lower()
    p = re.sub(r"[^a-z0-9\s\-&/]+", " ", p)
    p = re.sub(r"\s+", " ", p).strip()
    tokens = []
    for t in p.split():
        if t in STOPWORDS: continue
        import re as _re
        t2 = _re.sub(r"(ing|ed|ies|s)$", lambda m: {"ies":"y"}.get(m.group(1), ""), t)
        if t2 and t2 not in STOPWORDS:
            tokens.append(t2)
    return " ".join(tokens) if tokens else p

def build_canon_counts(results: List[Dict[str, Any]],
                       groups: List[Optional[str]],
                       ids: List[Any]) -> Tuple[
                           Dict[str,int], Dict[str,collections.Counter], Dict[str,collections.Counter], Dict[str,set],
                           Dict[str,int], Dict[str,collections.Counter], Dict[str,collections.Counter], Dict[str,set]
                       ]:
    pos_counts: Dict[str,int] = {}
    pos_variants: Dict[str,collections.Counter] = collections.defaultdict(collections.Counter)
    pos_group_counts: Dict[str,collections.Counter] = collections.defaultdict(collections.Counter)
    pos_ids: Dict[str,set] = collections.defaultdict(set)

    neg_counts: Dict[str,int] = {}
    neg_variants: Dict[str,collections.Counter] = collections.defaultdict(collections.Counter)
    neg_group_counts: Dict[str,collections.Counter] = collections.defaultdict(collections.Counter)
    neg_ids: Dict[str,set] = collections.defaultdict(set)

    for i, r in enumerate(results):
        g = groups[i] if (groups and i < len(groups)) else None
        _id = ids[i] if (ids and i < len(ids)) else None

        pos_set = set(r.get("positive_themes", []) or [])
        neg_set = set(r.get("negative_themes", []) or [])

        for phrase in pos_set:
            canon = normalize_phrase(phrase)
            if not canon: continue
            pos_counts[canon] = pos_counts.get(canon, 0) + 1
            pos_variants[canon][phrase] += 1
            if g: pos_group_counts[canon][g] += 1
            if _id is not None: pos_ids[canon].add(_id)

        for phrase in neg_set:
            canon = normalize_phrase(phrase)
            if not canon: continue
            neg_counts[canon] = neg_counts.get(canon, 0) + 1
            neg_variants[canon][phrase] += 1
            if g: neg_group_counts[canon][g] += 1
            if _id is not None: neg_ids[canon].add(_id)

    return (pos_counts, pos_variants, pos_group_counts, pos_ids,
            neg_counts, neg_variants, neg_group_counts, neg_ids)

def build_candidate_list(counts: Dict[str,int],
                         variants: Dict[str,collections.Counter],
                         group_counts: Dict[str,collections.Counter],
                         id_sets: Dict[str,set],
                         k: int) -> Tuple[List[Dict[str, Any]], Dict[int, List[Any]]]:
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
    out = []
    idx_to_ids: Dict[int, List[Any]] = {}
    for idx, (canon, cnt) in enumerate(items):
        variants_sorted = variants[canon].most_common(3)
        display = variants_sorted[0][0] if variants_sorted else canon
        groups_sorted = group_counts.get(canon, {}).most_common(6) if canon in group_counts else []
        ids_sorted = sorted(list(id_sets.get(canon, set())), key=lambda x: (str(x)))
        out.append({
            "index": idx,
            "display": display,
            "count": int(cnt),
            "groups": [{"name": g, "count": int(c)} for g, c in groups_sorted],
        })
        idx_to_ids[idx] = ids_sorted
    return out, idx_to_ids

def build_candidate_display_maps(pos_list, neg_list):
    pos_map = { normalize_phrase(t["display"]): t["display"] for t in pos_list }
    neg_map = { normalize_phrase(t["display"]): t["display"] for t in neg_list }
    return pos_map, neg_map
