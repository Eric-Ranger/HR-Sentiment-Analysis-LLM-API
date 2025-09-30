from typing import Any, Dict, List, Tuple
import pandas as pd

from .themes import normalize_phrase

def default_output_path(path: str) -> str:
    return (path[:-5] + "_with_insights.xlsx") if path.lower().endswith(".xlsx") else (path + "_with_insights.xlsx")

def list_to_candidates_df(lst: List[Dict[str,Any]], idx_to_ids: Dict[int, List[Any]]) -> pd.DataFrame:
    rows = []
    for t in lst:
        top_groups = ", ".join([g["name"] for g in t.get("groups", [])])
        ids_str = ", ".join(map(str, idx_to_ids.get(t["index"], [])))
        rows.append({
            "Index": t["index"],
            "Theme": t["display"],
            "Count": t["count"],
            "IDs": ids_str,
            "Top Groups": top_groups
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["Count","Theme"], ascending=[False, True])
    return df

def ids_for_indices(indices: List[int], idx_to_ids: Dict[int, List[Any]]) -> str:
    ids = set()
    for i in indices or []:
        ids.update(idx_to_ids.get(i, []))
    return ", ".join(map(str, sorted(ids, key=lambda x: (str(x)))))

def combine_pos_neg_candidates(pos_list, pos_idx_to_ids, neg_list, neg_idx_to_ids) -> pd.DataFrame:
    rows = []
    for t in pos_list:
        top_groups = ", ".join([g["name"] for g in t.get("groups", [])])
        ids_str = ", ".join(map(str, pos_idx_to_ids.get(t["index"], [])))
        rows.append({"Polarity": "Positive", "Theme": t["display"], "Count": t["count"], "IDs": ids_str, "Top Groups": top_groups})
    for t in neg_list:
        top_groups = ", ".join([g["name"] for g in t.get("groups", [])])
        ids_str = ", ".join(map(str, neg_idx_to_ids.get(t["index"], [])))
        rows.append({"Polarity": "Negative", "Theme": t["display"], "Count": t["count"], "IDs": ids_str, "Top Groups": top_groups})
    df = pd.DataFrame(rows, columns=["Polarity","Theme","Count","IDs","Top Groups"])
    if not df.empty:
        df = df.sort_values(["Count","Theme"], ascending=[False, True])
    return df

def row_top2_from_candidates(item, polarity: str, canon_to_display: Dict[str, str], global_counts: Dict[str, int]) -> str:
    raw = (item.get("positive_themes") if polarity == "pos" else item.get("negative_themes")) or []
    canons = []
    for p in raw:
        c = normalize_phrase(p)
        if c and c in canon_to_display:
            canons.append(c)
    if canons:
        ordered = sorted(set(canons), key=lambda c: (-global_counts.get(c, 0), canon_to_display[c]))
        return "; ".join(canon_to_display[c] for c in ordered[:2])
    cleaned = [p.strip() for p in raw if p and p.strip()]
    cleaned = sorted(set(cleaned), key=lambda s: (len(s), s.lower()))
    return "; ".join(cleaned[:2])
