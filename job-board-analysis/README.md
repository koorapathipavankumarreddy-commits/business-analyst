# Job-board applications analysis (Jul–Sep 2026)

| File | What it is |
|---|---|
| `report.pdf` | **Start here.** Note, chart, supporting tables, cleaning, method and tool use in 3 pages |
| `NOTE_TO_MANAGER.md` | The ~200-word note: three answers, one recommendation, caveats |
| `chart_q3_reply_speed.png` | The chart (Q3: how fast paid vs unpaid roles reply, and who never hears back) |
| `analysis.py` | All cleaning and analysis |
| `build_report.py` | Builds `report.pdf` from the outputs |
| `results.txt` | Full output of `analysis.py` (every number in the note comes from here) |
| `applications_clean.csv` | Cleaned data (1,200 rows) |
| `job-board-applications.csv` | The original dataset, unchanged |

## Re-run
```
pip install -r requirements.txt
python analysis.py job-board-applications.csv
python build_report.py
```
No randomness, so every run writes identical `results.txt`, `applications_clean.csv` and chart. Tested with Python 3, pandas 3.0, scipy 1.18, matplotlib 3.11, reportlab.

## Cleaning
- 6 exact duplicate rows removed (1,206 → 1,200; `application_id` is now unique).
- 9 `work_mode` values with odd casing (`On-site`, `Hybrid`, `Remote`) mapped to `on_site`, `hybrid`, `remote`.
- 15 blank `source` values labelled `unknown`: left out of Q1, kept in Q2 and Q3.
- Blank `days_to_first_reply` kept as "no reply yet", not filled in.
- Checked and fine: all dates in Jul–Sep 2026, steps 0–4, no negative reply times, funnel consistent (hired ⊂ interviewed ⊂ shortlisted ⊂ replied).
- Flagged but not changed: 11 shortlisted applicants with 0 steps done; 5 reply times of 20–32 days (all unpaid roles; plausible, so kept).

## Method
- **Q1:** hires ÷ applications × 100 per source, with 95% Wilson intervals and a chi-square test across sources (p = 0.004). Referral vs search alone is p = 0.065, so referral's lead over search is suggestive, not proven. Then the same rate within each role category, shown as hires/applications so the small cells are visible.
- **Q2:** shortlist rate for `steps_done == 4` vs 0–3, with Wilson intervals and Fisher's exact test, then checked step by step and within each role.
- **Q3:** paid = stipend > 0. Median, mean and 75th-percentile days among those who got a reply; share with no reply among all applications; Fisher's exact test on the no-reply share. Checked by month and by role, and checked that the no-reply share is no higher for the last two weeks of September (it isn't: 14% vs 13% paid, 30% vs 30% unpaid), so blanks are not mainly "too recent to have a reply".
- **Caveat on hires:** hire rate falls by month applied (7.0 → 5.0 → 4.0 per 100), most likely because September pipelines are still open. Source mix is similar each month, so the Q1 ranking is unlikely to be distorted by this, but absolute hire rates are understated.

## Tool use
An AI assistant (Claude, by Anthropic) wrote `analysis.py` and `build_report.py`, made the chart and drafted the note and report. Changes I made: none so far.
