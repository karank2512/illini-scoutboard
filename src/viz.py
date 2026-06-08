"""
viz.py
------
Plotly chart builders + table helpers. Kept presentational only — no math here.
Illinois orange (#E84A27) and navy (#13294B) for brand fit.
"""

from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go

from .data_loader import METRIC_LABELS

ILLINI_ORANGE = "#E84A27"
ILLINI_NAVY = "#13294B"


def score_gauge(score: int) -> go.Figure:
    color = ILLINI_ORANGE if score >= 0 else "#777777"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"suffix": "", "font": {"size": 44}},
        gauge={
            "axis": {"range": [-100, 100], "tickwidth": 1},
            "bar": {"color": color},
            "steps": [
                {"range": [-100, -40], "color": "#f2d7d5"},
                {"range": [-40, -12], "color": "#fae5d3"},
                {"range": [-12, 12], "color": "#f4f6f6"},
                {"range": [12, 40], "color": "#fdebd0"},
                {"range": [40, 100], "color": "#fdebd0"},
            ],
            "threshold": {"line": {"color": ILLINI_NAVY, "width": 3},
                          "thickness": 0.75, "value": score},
        },
        title={"text": "Matchup Advantage Score (Illinois POV)"},
    ))
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=60, b=10))
    return fig


def efficiency_bar(ill, opp) -> go.Figure:
    cats = ["Adj. Off. Eff.", "Adj. Def. Eff.", "Net Rating", "Tempo"]
    ill_vals = [ill.adj_oe, ill.adj_de, ill.net_rating, ill.adj_tempo]
    opp_vals = [opp.adj_oe, opp.adj_de, opp.net_rating, opp.adj_tempo]
    fig = go.Figure()
    fig.add_bar(name="Illinois", x=cats, y=ill_vals, marker_color=ILLINI_ORANGE)
    fig.add_bar(name=opp.team, x=cats, y=opp_vals, marker_color=ILLINI_NAVY)
    fig.update_layout(barmode="group", height=380, legend_title_text="",
                      margin=dict(l=20, r=20, t=30, b=20),
                      yaxis_title="Value")
    return fig


def four_factor_radar(factor_rows) -> go.Figure:
    factors = [r["Factor"] for r in factor_rows]
    net = [r["Net (z)"] for r in factor_rows]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=net + [net[0]], theta=factors + [factors[0]],
        fill="toself", name="Illinois edge (z)", line_color=ILLINI_ORANGE))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[-2.5, 2.5])),
        height=380, margin=dict(l=40, r=40, t=30, b=30),
        title="Four-Factor Edge (positive = Illinois advantage)")
    return fig


def comparison_table(ill, opp) -> pd.DataFrame:
    rows = []
    pct_cols = {"efg_o", "efg_d", "tov_o", "tov_d", "orb_o", "orb_d", "ftr_o",
                "ftr_d", "three_rate_o", "three_rate_d", "three_pct_o",
                "three_pct_d", "two_pct_o", "two_pct_d", "ft_pct"}
    for col, label in METRIC_LABELS.items():
        iv, ov = ill[col], opp[col]
        if col in pct_cols:
            ivs, ovs = f"{iv*100:.1f}%", f"{ov*100:.1f}%"
        else:
            ivs, ovs = f"{iv:.1f}", f"{ov:.1f}"
        rows.append({"Metric": label, "Illinois": ivs, opp.team: ovs})
    return pd.DataFrame(rows)


def watchlist_table(players_df: pd.DataFrame) -> pd.DataFrame:
    if players_df is None or players_df.empty:
        return pd.DataFrame()
    df = players_df.copy()
    if "usage" in df.columns:
        df = df.sort_values("usage", ascending=False)
    rename = {"player": "Player", "pos": "Pos", "min_pct": "Min%",
              "usage": "Usage%", "ppg": "PPG", "efg": "eFG%",
              "three_pct": "3P%", "role": "Scouting Note"}
    df = df.rename(columns=rename)
    for c in ["eFG%", "3P%"]:
        if c in df.columns:
            df[c] = (df[c] * 100).round(1)
    return df