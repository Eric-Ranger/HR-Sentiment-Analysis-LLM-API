# HR Insights

End-to-end HR insights pipeline:
- Row-level sentiment
- Theme extraction (predefined taxonomy + free-form)
- Canonicalization & counts with group rollups
- Executive summary bullets with supporting IDs
- Likert consensus table
- Excel workbook output with multiple sheets

## Quickstart

1. **Python >= 3.10** recommended.
2. `cp .env.example .env.local` and fill in your Azure OpenAI values.
3. `pip install -r requirements.txt`
4. Place your input Excel (e.g., `data.xlsx`) with a sheet `Written Feedback` (or set `SHEET_NAME` in `config.py`).
5. Run:

```bash
python -m hr_insights.cli data.xlsx
# or specify output
python -m hr_insights.cli data.xlsx output.xlsx
```

## Input expectations

- A free-text column named `comment` (edit in `config.py` if different).
- Optional `id` column; if missing, IDs are synthesized as 1..N.
- Optional group column `business_unit` (used for parenthetical groups in bullets).

## Output sheets

- `Sentiment (Row-level)`
- `Predefined Themes Summary`
- `Pos Predefined Cand`
- `Neg Predefined Cand`
- `Statement Consensus (All)`
- `New Themes Summary`
- `Pos New Cand`
- `Neg New Cand`

(Optionally enable the combined “New Themes (All)” in `cli.py`.)

## Environment variables

See `.env.example`. The key ones:

- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_DEPLOYMENT`
- `AZURE_OPENAI_API_VERSION` (defaults to `2024-02-15-preview`)

## Notes

- Uses robust JSON parsing with a fallback that writes model output to a temp file if malformed.
- Tenacity handles retry/backoff on transient errors (429/5xx/timeouts).
- If you change model/deployment names, update `.env.local`.

## License

MIT (or your preferred)
