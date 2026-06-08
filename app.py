"""
Illini ScoutBoard — Opponent Prep & Player Matchup Intelligence
Run: python -m streamlit run app.py
"""

import pandas as pd
import streamlit as st

from src.data_loader import get_team_pool, list_teams, get_sample_players
from src.features import (
    add_derived_metrics, compute_pool_stats, get_team_row, has_four_factors,
)
from src.matchup_model import compute_matchup
from src import viz

st.set_page_config(page_title="Illini ScoutBoard", page_icon="🟧", layout="wide")

st.markdown(
    "<h1 style='color:#E84A27;margin-bottom:0'>Illini ScoutBoard</h1>"
    "<p style='color:#13294B;font-size:1.05rem;margin-top:2px'>"
    "Opponent Prep &amp; Player Matchup Intelligence</p>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Data source")
    source = st.radio(
        "Where should the team pool come from?",
        ["Sample data (offline demo)", "Live BartTorvik", "Upload CSV"], index=0,
    )
    year = st.number_input("Season (end year)", 2008, 2026, 2025, 1)
    csv_file = None
    if source == "Upload CSV":
        csv_file = st.file_uploader("Upload team-pool CSV", type=["csv"])
        st.caption("Full four-factor schema documented in the README.")
    if source == "Live BartTorvik":
        st.caption("Pulls BartTorvik's public {year}_team_results.csv "
                   "(efficiency + tempo). Four factors need a CSV upload.")
    src_key = {"Sample data (offline demo)": "Sample",
               "Live BartTorvik": "Live BartTorvik",
               "Upload CSV": "Upload CSV"}[source]

df, status, used = get_team_pool(src_key, year=year, csv_file=csv_file)
df = add_derived_metrics(df)
pool_stats = compute_pool_stats(df)
ff_available = has_four_factors(df)

(st.success if used in ("live", "csv") else st.info)(status)
if used == "live" and not ff_available:
    st.warning(
        "Live mode: scoring uses **real efficiency + tempo** (the model's "
        "65% backbone). Four-factor detail isn't in BartTorvik's public bulk "
        "file — upload a four-factor CSV to unlock the style breakdown, radar, "
        "and player watchlist."
    )

teams = list_teams(df)
default_ill = "Illinois" if "Illinois" in teams else teams[0]
c1, c2 = st.columns(2)
with c1:
    team_a = st.selectbox("Your team", teams, index=teams.index(default_ill))
with c2:
    opp_options = [t for t in teams if t != team_a]
    team_b = st.selectbox("Opponent", opp_options, index=0)

ill = get_team_row(df, team_a)
opp = get_team_row(df, team_b)
if ill is None or opp is None:
    st.error("Could not find both teams in the pool.")
    st.stop()

result = compute_matchup(ill, opp, pool_stats, has_ff=ff_available)

st.divider()
g1, g2 = st.columns([1, 1.3])
with g1:
    st.plotly_chart(viz.score_gauge(result["score"]), width='stretch')
with g2:
    st.subheader("Read")
    st.markdown(f"**{result['summary']}**")
    if result["mode"] == "full":
        st.markdown(
            f"- Efficiency-margin backbone: **{result['eff_points']:+.1f} pts** "
            f"(z = {result['eff_edge_z']:+.2f})\n"
            f"- Four-factor style matchup: **{result['ff_points']:+.1f} pts**")
    else:
        st.markdown(
            f"- Driven entirely by adjusted efficiency margin: "
            f"**{result['eff_points']:+.1f} pts** (z = {result['eff_edge_z']:+.2f})")
    st.caption("Score ranges -100 (heavy underdog) to +100 (heavy favorite), "
               "from your team's perspective.")

st.divider()
st.subheader("Team comparison")
if ff_available:
    cc1, cc2 = st.columns(2)
    with cc1:
        st.plotly_chart(viz.efficiency_bar(ill, opp), width='stretch')
    with cc2:
        st.plotly_chart(viz.four_factor_radar(result["factor_rows"]), width='stretch')
else:
    st.plotly_chart(viz.efficiency_bar(ill, opp), width='stretch')

comp = viz.comparison_table(ill, opp)
if not ff_available:
    keep = ["Adj. Offensive Efficiency", "Adj. Defensive Efficiency", "Tempo (poss/40)"]
    comp = comp[comp["Metric"].isin(keep)]
st.dataframe(comp, width='stretch', hide_index=True)

if ff_available:
    with st.expander("Four-factor edge breakdown (how the style points were earned)"):
        st.dataframe(pd.DataFrame(result["factor_rows"]), width='stretch', hide_index=True)
        st.caption("Off/Def edges in pool z-units. Positive favors your team. "
                   "Weights follow Dean Oliver's four factors.")

st.divider()
st.subheader("Game plan recommendations")
for header, bullets in result["recommendations"].items():
    st.markdown(f"**{header}**")
    for b in bullets:
        st.markdown(f"- {b}")

st.divider()
st.subheader(f"Opponent player watchlist — {team_b}")
wl = viz.watchlist_table(get_sample_players(team_b))
if wl.empty:
    st.caption("No player-level data for this opponent in the current pool. "
               "Add a players CSV to populate the watchlist (see README).")
else:
    st.dataframe(wl, width='stretch', hide_index=True)
    st.caption("Sorted by usage. Names/roles are illustrative in sample mode.")

st.divider()
st.caption("Sample numbers are illustrative, not live ratings. Live mode pulls "
           "real efficiency + tempo from BartTorvik's public bulk file.")