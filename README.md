# Illini ScoutBoard — Opponent Prep & Player Matchup Intelligence

A Streamlit scouting app for the Illinois Men's Basketball staff. Pick Illinois
and an opponent, and get a four-factor comparison, a transparent **Matchup
Advantage Score (−100 → +100)**, plain-English game-plan bullets, and an
opponent player watchlist — all from free/public college basketball data.

> The model is intentionally **interpretable**: a weighted blend of adjusted
> efficiency margin and Dean Oliver's four factors. No black box.

## Features
- Team comparison: Adj. OE/DE, tempo, eFG%, turnover rate, OReb rate, FT rate,
  3PA rate, 3P%, 2P% (offense and defense).
- Matchup Advantage Score with a component breakdown (you can see *why*).
- Game-plan recommendations driven by the biggest edges and risks.
- Opponent player watchlist (when player data is available).
- **Always runs**: built-in sample data fallback.

## Quickstart
```bash
git clone https://github.com/<you>/illini-scoutboard.git
cd illini-scoutboard
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
Open the local URL Streamlit prints (usually http://localhost:8501).

## Data sources (all free / public)
- **BartTorvik** (`barttorvik.com`) — tempo-free team stats & four factors.
- **Sports Reference – College Basketball** — team/player box stats.
- **NCAA public stats** — official team stats.
- **Basketball Reference** — where applicable.

This app does **not** use paid KenPom data and does **not** bypass paywalls.

### Three ways to load data
1. **Sample data (default)** — illustrative placeholders so the app runs offline.
2. **Live BartTorvik** — best-effort pull of `trank.php?year=YYYY&csv=1`.
   BartTorvik sits behind Cloudflare browser verification and its CSV column
   order is **unofficial**, so the loader validates the result and falls back
   to sample data if anything looks off. Treat this as a convenience, not a
   guarantee.
3. **Upload CSV (recommended for real numbers)** — fully under your control.

### CSV schema (team pool)
One row per team. Required: `team`. Recommended: `conf` + the columns below.
Rates are decimals (e.g. `0.540`), efficiencies are per-100-possessions.

team, conf,
adj_oe, adj_de, adj_tempo,
efg_o, efg_d,
tov_o, tov_d,        # tov_o = own TO rate; tov_d = opponent TO rate forced
orb_o, orb_d,        # orb_o = OReb rate; orb_d = DReb rate
ftr_o, ftr_d,        # FTA/FGA for & allowed
three_rate_o, three_rate_d,
three_pct_o, three_pct_d,
two_pct_o, two_pct_d,
ft_pct

Missing numeric columns are filled with the pool mean so the app still runs.

### How to build that CSV from public data (manual export)
- On **BartTorvik**, open the Team Stats / four-factors view, set your season,
  and copy the table into a spreadsheet (or use the `csv=1` URL when it loads).
- On **Sports Reference**, each team page has a "Share & Export → Get table as
  CSV" option for the season stats and the opponent stats tables. Combine the
  "team" and "opponent" tables to get the `_o` (offense) and `_d` (defense)
  columns.
- Map the headers to the schema above, save as `.csv`, and upload.

### Player watchlist data (optional)
Provide a players CSV with columns:
`team, player, pos, min_pct, usage, ppg, efg, three_pct, role`
and wire it into `get_sample_players` (or extend `data_loader.py`).

## Project structure

app.py            Streamlit UI
src/data_loader.py  sample data + CSV + live pull
src/features.py     derived metrics + z-score pool stats (scikit-learn)
src/matchup_model.py transparent scoring + recommendations
src/viz.py          plotly charts + tables

## The model in one paragraph
Each metric is standardized into a **z-score relative to the loaded pool**
(scikit-learn `StandardScaler`). The headline score is
`25 × (0.65 × efficiency_edge + 0.35 × weighted_four_factor_edge)`, clamped to
[−100, +100]. The four-factor term weights Shooting 0.40, Turnovers 0.25,
Rebounding 0.20, Free Throws 0.15, scoring both Illinois-offense-vs-opponent-
defense and Illinois-defense-vs-opponent-offense. Recommendations are generated
from the largest positive edges (attack) and largest negative edges (risk).

## Disclaimers
Sample numbers are illustrative, not live ratings. This is a decision-support
tool; it informs prep, it doesn't replace film or coaching judgment.