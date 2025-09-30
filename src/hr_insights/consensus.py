from typing import Any, Optional, List
import math
import pandas as pd

CONS_POS_VALUES = {"agree", "strongly agree"}
CONS_NEG_VALUES = {"disagree", "strongly disagree"}

def _cons_val(x: Any) -> Optional[str]:
    if x is None or (isinstance(x, float) and math.isnan(x)): return None
    s = str(x).strip().lower()
    return s if s in (CONS_POS_VALUES | CONS_NEG_VALUES) else None

def consensus_full_table(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    rows = []
    for col in cols:
        if col not in df.columns:
            rows.append({"Statement": col, "Agree": 0, "Disagree": 0,
                         "Total_Responses": 0, "Percent_Positive": None})
            continue
        pos = neg = 0
        for i in range(len(df)):
            v = _cons_val(df.iloc[i][col])
            if v in CONS_POS_VALUES: pos += 1
            elif v in CONS_NEG_VALUES: neg += 1
        total = pos + neg
        pct_pos = round((pos / total) * 100, 1) if total > 0 else None
        rows.append({
            "Statement": col,
            "Agree": pos,
            "Disagree": neg,
            "Total_Responses": total,
            "Percent_Positive": pct_pos
        })

    def sort_key(r):
        pct = r["Percent_Positive"] if r["Percent_Positive"] is not None else -1
        return (-pct, -r["Total_Responses"], r["Statement"])
    rows.sort(key=sort_key)
    return pd.DataFrame(rows)
