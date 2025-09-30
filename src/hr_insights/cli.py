import sys
from typing import Tuple, List, Any
import pandas as pd

from .config import (
    SHEET_NAME, ID_COL, TEXT_COL, GROUP_COL,
    BATCH_SIZE, TOP_CANON_FOR_SUMMARY, TARGET_BULLETS, CONSENSUS_COLUMNS
)
from .sentiment import analyze_sentiment_series
from .themes import (
    extract_predefined_themes, extract_new_themes,
    build_canon_counts, build_candidate_list, build_candidate_display_maps
)
from .summarize import summarize_bullets
from .consensus import consensus_full_table
from .output_utils import (
    default_output_path, list_to_candidates_df, ids_for_indices,
    combine_pos_neg_candidates, row_top2_from_candidates
)

def main():
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data.xlsx"
    output_path = sys.argv[2] if len(sys.argv) > 2 else None

    df = pd.read_excel(input_path, sheet_name=SHEET_NAME, engine="openpyxl")

    if ID_COL not in df.columns:
        df[ID_COL] = range(1, len(df) + 1)
    if TEXT_COL not in df.columns:
        raise ValueError(f"Missing required text column '{TEXT_COL}'. Available: {list(df.columns)}")

    # ---------- THEMES (predefined) ----------
    per_item = extract_predefined_themes(df, TEXT_COL, batch_size=BATCH_SIZE)

    groups = df[GROUP_COL].tolist() if GROUP_COL and GROUP_COL in df.columns else [None]*len(df)
    ids = df[ID_COL].tolist()
    (pos_counts, pos_variants, pos_group_counts, pos_ids,
     neg_counts, neg_variants, neg_group_counts, neg_ids) = build_canon_counts(per_item, groups, ids)

    pos_list, pos_idx_to_ids = build_candidate_list(pos_counts, pos_variants, pos_group_counts, pos_ids, TOP_CANON_FOR_SUMMARY)
    neg_list, neg_idx_to_ids = build_candidate_list(neg_counts, neg_variants, neg_group_counts, neg_ids, TOP_CANON_FOR_SUMMARY)

    pos_canon_to_display, neg_canon_to_display = build_candidate_display_maps(pos_list, neg_list)

    # ---------- SENTIMENT (row-level) ----------
    sent = analyze_sentiment_series(df[TEXT_COL], batch_size=BATCH_SIZE)

    df_sent = df.copy()
    df_sent["sentiment_label"] = [r["label"] for r in sent]
    df_sent["sentiment_confidence"] = [r["confidence"] for r in sent]
    df_sent["sentiment_rationale"] = [r["rationale"] for r in sent]
    df_sent["Predefined Positive Themes"] = [
        row_top2_from_candidates(per_item[i], "pos", pos_canon_to_display, pos_counts) for i in range(len(per_item))
    ]
    df_sent["Predefined Negative Themes"] = [
        row_top2_from_candidates(per_item[i], "neg", neg_canon_to_display, neg_counts) for i in range(len(per_item))
    ]

    # ---------- Executive Summary (predefined) ----------
    bullets = summarize_bullets(pos_list, neg_list)

    rows = []
    for b in bullets.get("positive_bullets", []):
        text = b.get("text", "")
        ids_str = ids_for_indices(b.get("indices", []), pos_idx_to_ids)
        rows.append(("POSITIVE THEMES", text, ids_str))
    for b in bullets.get("negative_bullets", []):
        text = b.get("text", "")
        ids_str = ids_for_indices(b.get("indices", []), neg_idx_to_ids)
        rows.append(("OPPORTUNITIES TO EXPLORE", text, ids_str))

    # ---------- Consensus table ----------
    present_consensus = [c for c in CONSENSUS_COLUMNS if c in df.columns]
    df_consensus_all = consensus_full_table(df, present_consensus if present_consensus else CONSENSUS_COLUMNS)

    # ---------- Candidate tabs (predefined) ----------
    df_pos_cand = list_to_candidates_df(pos_list, pos_idx_to_ids)
    df_neg_cand = list_to_candidates_df(neg_list, neg_idx_to_ids)

    # ---------- NEW THEMES (free-form) ----------
    new_per_item = extract_new_themes(df, TEXT_COL, batch_size=BATCH_SIZE)

    (pos_counts_new, pos_variants_new, pos_group_counts_new, pos_ids_new,
     neg_counts_new, neg_variants_new, neg_group_counts_new, neg_ids_new) = build_canon_counts(new_per_item, groups, ids)

    pos_new_list, pos_new_idx_to_ids = build_candidate_list(pos_counts_new, pos_variants_new, pos_group_counts_new, pos_ids_new, TOP_CANON_FOR_SUMMARY)
    neg_new_list, neg_new_idx_to_ids = build_candidate_list(neg_counts_new, neg_variants_new, neg_group_counts_new, neg_ids_new, TOP_CANON_FOR_SUMMARY)

    bullets_new = summarize_bullets(pos_new_list, neg_new_list)
    rows_new = []
    for b in bullets_new.get("positive_bullets", []):
        text = b.get("text", "")
        ids_str = ids_for_indices(b.get("indices", []), pos_new_idx_to_ids)
        rows_new.append(("POSITIVE THEMES", text, ids_str))
    for b in bullets_new.get("negative_bullets", []):
        text = b.get("text", "")
        ids_str = ids_for_indices(b.get("indices", []), neg_new_idx_to_ids)
        rows_new.append(("OPPORTUNITIES TO EXPLORE", text, ids_str))

    from .themes import build_candidate_display_maps as _mk_maps
    pos_new_canon_to_display, neg_new_canon_to_display = _mk_maps(pos_new_list, neg_new_list)

    df_sent["New Positive Themes"] = [
        row_top2_from_candidates(new_per_item[i], "pos", pos_new_canon_to_display, pos_counts_new)
        for i in range(len(df))
    ]
    df_sent["New Negative Themes"] = [
        row_top2_from_candidates(new_per_item[i], "neg", neg_new_canon_to_display, neg_counts_new)
        for i in range(len(df))
    ]

    df_pos_new_cand = list_to_candidates_df(pos_new_list, pos_new_idx_to_ids)
    df_neg_new_cand = list_to_candidates_df(neg_new_list, neg_new_idx_to_ids)

    # ---------- Save Excel ----------
    out_path = output_path or default_output_path(input_path)
    with pd.ExcelWriter(out_path, engine="openpyxl") as w:
        df_sent.to_excel(w, sheet_name="Sentiment (Row-level)", index=False)
        pd.DataFrame(rows, columns=["Section","Bullet","IDs"]).to_excel(w, sheet_name="Predefined Themes Summary", index=False)
        df_pos_cand.to_excel(w, sheet_name="Pos Predefined Cand", index=False)
        df_neg_cand.to_excel(w, sheet_name="Neg Predefined Cand", index=False)
        df_consensus_all.to_excel(w, sheet_name="Statement Consensus (All)", index=False)
        pd.DataFrame(rows_new, columns=["Section","Bullet","IDs"]).to_excel(w, sheet_name="New Themes Summary", index=False)
        df_pos_new_cand.to_excel(w, sheet_name="Pos New Cand", index=False)
        df_neg_new_cand.to_excel(w, sheet_name="Neg New Cand", index=False)
        # Optional combined:
        # combine_pos_neg_candidates(pos_new_list, pos_new_idx_to_ids, neg_new_list, neg_new_idx_to_ids).to_excel(w, sheet_name="New Themes (All)", index=False)

    print(f"Wrote: {out_path}")
    print("Executive Summary preview:")
    for sec, bullet, ids_str in (rows[:8] if len(rows) > 8 else rows):
        print(f"[{sec}] {bullet} {'| IDs: ' + ids_str if ids_str else ''}")

if __name__ == "__main__":
    main()
