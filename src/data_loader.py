"""
data_loader.py
--------------
Data sources, in priority order:

1. CSV upload  -> real public four-factor data (documented schema in README).
2. Live pull   -> BartTorvik's SANCTIONED bulk file: {year}_team_results.csv
                  (efficiency + tempo + record; NOT four factors).
3. Sample data -> illustrative, hard-coded so the app ALWAYS runs.

Why the bulk file and not scraping: BartTorvik's dynamic pages (trank.php,
teamstats.php) sit behind Cloudflare browser verification. The site owner
publishes static {year}_team_results.csv / .json files precisely so people
don't scrape the HTML, and asks that you use them. We do.

The four factors (eFG/TOV/ORB/FTR + shooting splits) are not in that bulk file,
so live mode fills them as NaN and the app runs an efficiency-only model with a
clear prompt to upload a four-factor CSV for the full breakdown.

IMPORTANT: SAMPLE_TEAMS values are illustrative placeholders, NOT live ratings.
"""

from __future__ import annotations
import pandas as pd
import requests

# ----------------------------------------------------------------------------
# Canonical schema. _o = own (offense), _d = what the team allows (defense).
# ----------------------------------------------------------------------------
NUMERIC_COLS = [
    "adj_oe", "adj_de", "adj_tempo",
    "efg_o", "efg_d",
    "tov_o", "tov_d",
    "orb_o", "orb_d",
    "ftr_o", "ftr_d",
    "three_rate_o", "three_rate_d",
    "three_pct_o", "three_pct_d",
    "two_pct_o", "two_pct_d",
    "ft_pct",
]
ALL_COLS = ["team", "conf"] + NUMERIC_COLS

# Four-factor columns are the ones live BartTorvik can't supply.
FOUR_FACTOR_COLS = [
    "efg_o", "efg_d", "tov_o", "tov_d", "orb_o", "orb_d", "ftr_o", "ftr_d",
    "three_rate_o", "three_rate_d", "three_pct_o", "three_pct_d",
    "two_pct_o", "two_pct_d",
]

METRIC_LABELS = {
    "adj_oe": "Adj. Offensive Efficiency",
    "adj_de": "Adj. Defensive Efficiency",
    "adj_tempo": "Tempo (poss/40)",
    "efg_o": "eFG% (Off)",
    "efg_d": "eFG% Allowed (Def)",
    "tov_o": "Turnover Rate (Off)",
    "tov_d": "Turnovers Forced (Def)",
    "orb_o": "Off. Rebound Rate",
    "orb_d": "Def. Rebound Rate",
    "ftr_o": "Free Throw Rate (Off)",
    "ftr_d": "Free Throw Rate Allowed",
    "three_rate_o": "3PA Rate (Off)",
    "three_rate_d": "3PA Rate Allowed",
    "three_pct_o": "3P% (Off)",
    "three_pct_d": "3P% Allowed",
    "two_pct_o": "2P% (Off)",
    "two_pct_d": "2P% Allowed",
    "ft_pct": "FT%",
}

# ----------------------------------------------------------------------------
# Illustrative sample data (placeholders, recent-season style). NOT live data.
# ----------------------------------------------------------------------------
SAMPLE_TEAMS = [
    dict(team="Illinois", conf="B10", adj_oe=119.5, adj_de=95.0, adj_tempo=68.5,
         efg_o=0.540, efg_d=0.478, tov_o=0.165, tov_d=0.182, orb_o=0.355, orb_d=0.725,
         ftr_o=0.345, ftr_d=0.300, three_rate_o=0.405, three_rate_d=0.360,
         three_pct_o=0.355, three_pct_d=0.328, two_pct_o=0.528, two_pct_d=0.470, ft_pct=0.720),
    dict(team="Purdue", conf="B10", adj_oe=121.0, adj_de=98.5, adj_tempo=65.0,
         efg_o=0.552, efg_d=0.495, tov_o=0.150, tov_d=0.160, orb_o=0.330, orb_d=0.700,
         ftr_o=0.330, ftr_d=0.310, three_rate_o=0.430, three_rate_d=0.380,
         three_pct_o=0.378, three_pct_d=0.335, two_pct_o=0.540, two_pct_d=0.500, ft_pct=0.745),
    dict(team="Michigan State", conf="B10", adj_oe=112.0, adj_de=93.5, adj_tempo=67.0,
         efg_o=0.515, efg_d=0.470, tov_o=0.170, tov_d=0.195, orb_o=0.370, orb_d=0.745,
         ftr_o=0.355, ftr_d=0.285, three_rate_o=0.350, three_rate_d=0.340,
         three_pct_o=0.340, three_pct_d=0.315, two_pct_o=0.520, two_pct_d=0.465, ft_pct=0.700),
    dict(team="Wisconsin", conf="B10", adj_oe=116.0, adj_de=99.0, adj_tempo=63.5,
         efg_o=0.530, efg_d=0.500, tov_o=0.140, tov_d=0.155, orb_o=0.300, orb_d=0.715,
         ftr_o=0.300, ftr_d=0.295, three_rate_o=0.420, three_rate_d=0.355,
         three_pct_o=0.360, three_pct_d=0.340, two_pct_o=0.515, two_pct_d=0.505, ft_pct=0.780),
    dict(team="Maryland", conf="B10", adj_oe=114.0, adj_de=96.5, adj_tempo=66.0,
         efg_o=0.522, efg_d=0.482, tov_o=0.168, tov_d=0.178, orb_o=0.310, orb_d=0.720,
         ftr_o=0.320, ftr_d=0.305, three_rate_o=0.395, three_rate_d=0.365,
         three_pct_o=0.350, three_pct_d=0.325, two_pct_o=0.510, two_pct_d=0.480, ft_pct=0.730),
    dict(team="UCLA", conf="B10", adj_oe=110.5, adj_de=94.0, adj_tempo=64.5,
         efg_o=0.508, efg_d=0.468, tov_o=0.175, tov_d=0.190, orb_o=0.340, orb_d=0.730,
         ftr_o=0.335, ftr_d=0.280, three_rate_o=0.360, three_rate_d=0.350,
         three_pct_o=0.335, three_pct_d=0.310, two_pct_o=0.505, two_pct_d=0.460, ft_pct=0.715),
    dict(team="Rutgers", conf="B10", adj_oe=108.0, adj_de=100.5, adj_tempo=66.5,
         efg_o=0.500, efg_d=0.505, tov_o=0.180, tov_d=0.185, orb_o=0.345, orb_d=0.700,
         ftr_o=0.350, ftr_d=0.330, three_rate_o=0.330, three_rate_d=0.375,
         three_pct_o=0.330, three_pct_d=0.345, two_pct_o=0.500, two_pct_d=0.510, ft_pct=0.690),
    dict(team="Nebraska", conf="B10", adj_oe=111.5, adj_de=101.0, adj_tempo=65.5,
         efg_o=0.518, efg_d=0.510, tov_o=0.160, tov_d=0.165, orb_o=0.290, orb_d=0.710,
         ftr_o=0.310, ftr_d=0.315, three_rate_o=0.440, three_rate_d=0.385,
         three_pct_o=0.365, three_pct_d=0.350, two_pct_o=0.510, two_pct_d=0.515, ft_pct=0.760),
    dict(team="Iowa", conf="B10", adj_oe=117.0, adj_de=104.0, adj_tempo=71.5,
         efg_o=0.545, efg_d=0.520, tov_o=0.150, tov_d=0.150, orb_o=0.305, orb_d=0.690,
         ftr_o=0.300, ftr_d=0.340, three_rate_o=0.450, three_rate_d=0.395,
         three_pct_o=0.380, three_pct_d=0.355, two_pct_o=0.530, two_pct_d=0.525, ft_pct=0.770),
    dict(team="Houston", conf="B12", adj_oe=118.0, adj_de=89.0, adj_tempo=62.0,
         efg_o=0.525, efg_d=0.450, tov_o=0.155, tov_d=0.205, orb_o=0.385, orb_d=0.740,
         ftr_o=0.360, ftr_d=0.270, three_rate_o=0.400, three_rate_d=0.330,
         three_pct_o=0.360, three_pct_d=0.300, two_pct_o=0.520, two_pct_d=0.450, ft_pct=0.710),
]

SAMPLE_PLAYERS = {
    "Purdue": [
        dict(player="Lead Big (sample)", pos="C", min_pct=82, usage=28.5, ppg=19.5, efg=0.610, three_pct=0.40, role="Post hub, draws doubles, elite FT"),
        dict(player="Primary Guard (sample)", pos="G", min_pct=85, usage=24.0, ppg=15.0, efg=0.540, three_pct=0.39, role="Pick-and-roll initiator, pull-up 3"),
        dict(player="Wing Shooter (sample)", pos="F", min_pct=70, usage=16.5, ppg=10.0, efg=0.580, three_pct=0.43, role="Spot-up, relocates off drives"),
    ],
    "Michigan State": [
        dict(player="Combo Guard (sample)", pos="G", min_pct=80, usage=25.0, ppg=14.0, efg=0.520, three_pct=0.36, role="Downhill, gets to rim and line"),
        dict(player="Stretch Four (sample)", pos="F", min_pct=72, usage=18.0, ppg=11.0, efg=0.560, three_pct=0.38, role="Trail 3, offensive rebounder"),
        dict(player="Rim Protector (sample)", pos="C", min_pct=65, usage=15.0, ppg=8.0, efg=0.620, three_pct=0.00, role="Lob threat, anchors the paint"),
    ],
    "Wisconsin": [
        dict(player="Veteran Guard (sample)", pos="G", min_pct=88, usage=27.0, ppg=18.0, efg=0.530, three_pct=0.40, role="High-usage, late-clock shotmaker"),
        dict(player="Pick-and-Pop Big (sample)", pos="F", min_pct=78, usage=20.0, ppg=12.5, efg=0.555, three_pct=0.37, role="Spaces the floor, slow but skilled"),
        dict(player="Slasher (sample)", pos="G", min_pct=68, usage=17.0, ppg=9.5, efg=0.510, three_pct=0.34, role="Cutter, transition scorer"),
    ],
    "Houston": [
        dict(player="Pressure Guard (sample)", pos="G", min_pct=84, usage=24.0, ppg=13.0, efg=0.520, three_pct=0.37, role="On-ball menace, forces TOs"),
        dict(player="Glass Forward (sample)", pos="F", min_pct=80, usage=19.0, ppg=12.0, efg=0.560, three_pct=0.35, role="Elite OReb, second-chance points"),
        dict(player="3-and-D Wing (sample)", pos="F", min_pct=74, usage=15.0, ppg=9.0, efg=0.575, three_pct=0.41, role="Corner 3, switchable defender"),
    ],
}


def get_sample_data() -> pd.DataFrame:
    return pd.DataFrame(SAMPLE_TEAMS)[ALL_COLS].copy()


def get_sample_players(team: str) -> pd.DataFrame:
    return pd.DataFrame(SAMPLE_PLAYERS.get(team, []))


def load_from_csv(file_or_buffer) -> pd.DataFrame:
    """Load a team pool from an uploaded CSV (full four-factor schema)."""
    df = pd.read_csv(file_or_buffer)
    df.columns = [c.strip().lower() for c in df.columns]
    if "team" not in df.columns:
        raise ValueError("CSV must include a 'team' column.")
    if "conf" not in df.columns:
        df["conf"] = "N/A"
    for c in NUMERIC_COLS:
        if c not in df.columns:
            df[c] = pd.NA
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # Fill gaps within present columns only; fully-absent columns stay NaN
    # (so the app can detect that four-factor data is missing).
    df[NUMERIC_COLS] = df[NUMERIC_COLS].apply(
        lambda s: s.fillna(s.mean()) if s.notna().any() else s
    )
    return df[ALL_COLS].copy()


# ----------------------------------------------------------------------------
# Live BartTorvik via the sanctioned bulk file: {year}_team_results.csv
# Header (leading columns are stable):
#   0 rank, 1 team, 2 conf, 3 record, 4 adjoe, 5 oe_rk, 6 adjde, 7 de_rk,
#   8 barthag, ... (last column) adjt  <- adjusted tempo
# Four factors are NOT in this file -> left as NaN.
# ----------------------------------------------------------------------------
_BULK_URL = "https://barttorvik.com/{year}_team_results.csv"
_UA = {"User-Agent": "Mozilla/5.0 (compatible; IlliniScoutBoard/1.0)"}


def fetch_barttorvik_bulk(year: int = 2025, timeout: int = 15) -> pd.DataFrame:
    """Returns a schema-compliant DataFrame (efficiency + tempo) or raises."""
    url = _BULK_URL.format(year=year)
    resp = requests.get(url, headers=_UA, timeout=timeout)
    resp.raise_for_status()
    text = resp.text
    if "<html" in text.lower() or "verifying your browser" in text.lower():
        raise RuntimeError("Got a browser-verification page instead of the CSV.")

    # Data rows are comma-clean; skip the header (which has a quirky quoted
    # combined column) and read positionally for the stable leading columns.
    import io
    raw = pd.read_csv(io.StringIO(text), header=None, skiprows=1)
    if raw.shape[1] < 9:
        raise RuntimeError("Unexpected bulk-file shape; aborting live parse.")

    out = pd.DataFrame()
    out["team"] = raw[1].astype(str).str.strip()
    out["conf"] = raw[2].astype(str).str.strip()
    out["adj_oe"] = pd.to_numeric(raw[4], errors="coerce")
    out["adj_de"] = pd.to_numeric(raw[6], errors="coerce")
    out["adj_tempo"] = pd.to_numeric(raw.iloc[:, -1], errors="coerce")  # adjt = last col

    # Four factors not available from this file.
    for c in FOUR_FACTOR_COLS + ["ft_pct"]:
        out[c] = pd.NA

    # Validate before trusting it.
    ok = (
        out["team"].notna().all()
        and out["adj_oe"].between(80, 140).mean() > 0.8
        and out["adj_de"].between(80, 140).mean() > 0.8
        and out["adj_tempo"].between(55, 80).mean() > 0.7
    )
    if not ok:
        raise RuntimeError("Live data failed validation (column layout may have changed).")

    out = out.dropna(subset=["adj_oe", "adj_de"]).reset_index(drop=True)
    return out[ALL_COLS]


def get_team_pool(source: str, year: int = 2025, csv_file=None):
    """Orchestrator. Returns (df, status_message, source_used)."""
    if source == "Upload CSV" and csv_file is not None:
        try:
            return load_from_csv(csv_file), "Loaded your uploaded CSV.", "csv"
        except Exception as e:
            return get_sample_data(), f"CSV failed ({e}). Using sample data.", "sample"

    if source == "Live BartTorvik":
        try:
            df = fetch_barttorvik_bulk(year=year)
            msg = (f"Live BartTorvik pull succeeded for {year} "
                   f"({len(df)} teams). Efficiency + tempo are real; four-factor "
                   f"detail needs a CSV upload (see README).")
            return df, msg, "live"
        except Exception as e:
            return get_sample_data(), (
                f"Live pull unavailable ({e}). Using sample data — "
                f"use the CSV path for real four-factor numbers."
            ), "sample"

    return get_sample_data(), "Using built-in sample data (illustrative).", "sample"


def list_teams(df: pd.DataFrame):
    return sorted(df["team"].unique().tolist())