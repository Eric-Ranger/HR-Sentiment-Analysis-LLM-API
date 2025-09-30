import json
from typing import Dict, Any, List

from .config import TARGET_BULLETS, AZURE_OPENAI_DEPLOYMENT
from .llm_client import client, retry_llm, safe_load_json
from .prompts import SUMMARIZE_SYSTEM, SUMMARIZE_SCHEMA

def _make_summary_user_content(pos_list: List[Dict[str,Any]],
                               neg_list: List[Dict[str,Any]],
                               target_n: int) -> str:
    head = "Summarize the following recurring themes into bullets. Respond as JSON matching this schema:\n"
    head += json.dumps(SUMMARIZE_SCHEMA, indent=2) + "\n\n"
    head += f"Target bullets per section: {target_n}\n"

    head += "\nPOSITIVE THEME CANDIDATES (index | phrase | count | groups):\n"
    for t in pos_list:
        gs = ", ".join([f"{g['name']}={g['count']}" for g in t.get("groups", [])])
        head += f"{t['index']}: '{t['display']}' | count={t['count']} | groups: {gs}\n"

    head += "\nNEGATIVE THEME CANDIDATES (index | phrase | count | groups):\n"
    for t in neg_list:
        gs = ", ".join([f"{g['name']}={g['count']}" for g in t.get("groups", [])])
        head += f"{t['index']}: '{t['display']}' | count={t['count']} | groups: {gs}\n"

    head += (
        "\nInstructions:\n"
        "- Merge near-duplicates and write concise bullets with parenthetical top groups.\n"
        "- For each bullet, include an `indices` array referencing the candidate indices you merged for that bullet.\n"
        "- Do not invent new content not present in candidates.\n"
    )
    return head

@retry_llm
def summarize_bullets(pos_list: List[Dict[str,Any]], neg_list: List[Dict[str,Any]]) -> Dict[str, Any]:
    resp = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        temperature=0,
        top_p=1,
        max_tokens=1400,
        response_format={"type":"json_object"},
        messages=[
            {"role":"system","content": SUMMARIZE_SYSTEM},
            {"role":"user","content": _make_summary_user_content(pos_list, neg_list, TARGET_BULLETS)},
        ],
    )
    data = safe_load_json(resp.choices[0].message.content)
    return {
        "positive_bullets": data.get("positive_bullets", []) or [],
        "negative_bullets": data.get("negative_bullets", []) or []
    }
