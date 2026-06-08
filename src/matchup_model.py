"""
matchup_model.py
----------------
Transparent matchup score from your team's perspective (-100 .. +100).

Full mode (four factors present):
    score = 25 * (0.65 * efficiency_edge + 0.35 * weighted_four_factor_edge)

Efficiency-only mode (live BartTorvik bulk file, no four factors):
    score = 25 * efficiency_edge
    ...and the app prompts for a CSV upload to unlock the style breakdown.

Everything is in pool z-units so it stays interpretable and auditable.
"""

from __future__ import annotations
from .features import z

FACTOR_WEIGHTS = {
    "Shooting": 0.40, "Turnovers": 0.25, "Rebounding": 0.20, "Free Throws": 0.15,
}
W_EFF = 0.65
W_FF = 0.35
SCORE_SCALE = 25.0


def _clamp(x, lo=-100, hi=100):
    return max(lo, min(hi, x))


def _factor_edges(ill, opp, ps):
    return {
        "Shooting": {
            "off": (z(ill.efg_o, "efg_o", ps) + z(opp.efg_d, "efg_d", ps)) / 2,
            "def": (-z(ill.efg_d, "efg_d", ps) - z(opp.efg_o, "efg_o", ps)) / 2,
        },
        "Turnovers": {
            "off": (-z(ill.tov_o, "tov_o", ps) - z(opp.tov_d, "tov_d", ps)) / 2,
            "def": (z(ill.tov_d, "tov_d", ps) + z(opp.tov_o, "tov_o", ps)) / 2,
        },
        "Rebounding": {
            "off": (z(ill.orb_o, "orb_o", ps) - z(opp.orb_d, "orb_d", ps)) / 2,
            "def": (z(ill.orb_d, "orb_d", ps) - z(opp.orb_o, "orb_o", ps)) / 2,
        },
        "Free Throws": {
            "off": (z(ill.ftr_o, "ftr_o", ps) + z(opp.ftr_d, "ftr_d", ps)) / 2,
            "def": (-z(ill.ftr_d, "ftr_d", ps) - z(opp.ftr_o, "ftr_o", ps)) / 2,
        },
    }


def _label(edge):
    if edge >= 0.80: return "Strong edge"
    if edge >= 0.30: return "Slight edge"
    if edge > -0.30: return "Even"
    if edge > -0.80: return "Slight risk"
    return "Watch out"


def compute_matchup(ill, opp, pool_stats, has_ff: bool = True) -> dict:
    ps = pool_stats
    eff_edge = z(ill.net_rating, "net_rating", ps) - z(opp.net_rating, "net_rating", ps)

    if not has_ff:
        score = int(round(_clamp(eff_edge * SCORE_SCALE)))
        return {
            "score": score,
            "mode": "efficiency_only",
            "eff_edge_z": round(eff_edge, 2),
            "eff_points": round(eff_edge * SCORE_SCALE, 1),
            "ff_points": 0.0,
            "factor_rows": [],
            "edges": {},
            "summary": _summary_text(ill, opp, score),
            "recommendations": _eff_only_recs(ill, opp),
        }

    edges = _factor_edges(ill, opp, ps)
    weighted_ff = sum(FACTOR_WEIGHTS[f] * (e["off"] + e["def"]) for f, e in edges.items())
    total_z = W_EFF * eff_edge + W_FF * weighted_ff
    score = int(round(_clamp(total_z * SCORE_SCALE)))

    factor_rows = []
    for f, e in edges.items():
        net = e["off"] + e["def"]
        factor_rows.append({
            "Factor": f, "Weight": FACTOR_WEIGHTS[f],
            "Off Edge": round(e["off"], 2), "Def Edge": round(e["def"], 2),
            "Net (z)": round(net, 2), "Read": _label(net),
            "Pts Contribution": round(W_FF * FACTOR_WEIGHTS[f] * net * SCORE_SCALE, 1),
        })

    return {
        "score": score,
        "mode": "full",
        "eff_edge_z": round(eff_edge, 2),
        "eff_points": round(W_EFF * eff_edge * SCORE_SCALE, 1),
        "ff_points": round(W_FF * weighted_ff * SCORE_SCALE, 1),
        "factor_rows": factor_rows,
        "edges": edges,
        "summary": _summary_text(ill, opp, score),
        "recommendations": generate_recommendations(ill, opp, edges, ps),
    }


def _summary_text(ill, opp, score):
    if score >= 40: tone = f"Illinois projects as a clear favorite over {opp.team}."
    elif score >= 12: tone = f"Illinois holds a real but manageable edge over {opp.team}."
    elif score > -12: tone = f"This is close to a coin flip; {opp.team} is a live opponent."
    elif score > -40: tone = f"{opp.team} is favored; Illinois needs its edges to show up."
    else: tone = f"{opp.team} is a significant challenge for Illinois."
    return f"Matchup Advantage Score: {score:+d}. {tone}"


def _eff_only_recs(ill, opp):
    """Recommendations available from efficiency + tempo alone."""
    attack, watch, tempo = [], [], []
    if ill.adj_oe > opp.adj_de:
        attack.append("Your offense rates above their defense — play with pace into your sets and trust your shot diet.")
    else:
        attack.append("Their defense is stout — value possessions and hunt high-quality looks.")
    if ill.adj_de < opp.adj_oe:
        watch.append("Your defense rates better than their offense — make them earn everything in the half court.")
    else:
        watch.append(f"{opp.team}'s offense is efficient — limit transition and second-chance points.")
    if ill.adj_tempo > opp.adj_tempo + 1.5:
        tempo.append("You like it faster than they do — push tempo and force them to defend in space.")
    elif opp.adj_tempo > ill.adj_tempo + 1.5:
        tempo.append("They prefer a faster game — control pace and get matched up in the half court.")
    else:
        tempo.append("Tempo profiles are similar — execution in the half court likely decides it.")
    return {
        "Where Illinois can attack": attack,
        "Defensive emphasis": watch,
        "Tempo": tempo,
        "Note": ["Upload a four-factor CSV to unlock shooting/turnover/rebounding/FT edges and the player watchlist."],
    }


def generate_recommendations(ill, opp, edges, ps):
    offense = sorted([(e["off"], f) for f, e in edges.items() if e["off"] >= 0.5], reverse=True)
    risks = sorted([(e["def"], f) for f, e in edges.items() if e["def"] <= -0.5])

    factor_phrase = {
        "Shooting": "Hunt your best shots early — the shot-quality matchup favors Illinois.",
        "Turnovers": "Play downhill and protect the ball; live-ball turnovers are where this tilts.",
        "Rebounding": "Crash the offensive glass — second-chance points are a real edge here.",
        "Free Throws": "Attack the rim and draw fouls; getting to the line is free offense here.",
    }
    risk_phrase = {
        "Shooting": f"{opp.team} can score efficiently — contest cleanly without fouling.",
        "Turnovers": f"{opp.team} forces turnovers; value each possession and limit risky passes.",
        "Rebounding": f"{opp.team} is dangerous on the glass — gang rebound and body up shooters.",
        "Free Throws": f"{opp.team} lives at the line — stay vertical and avoid cheap reach-ins.",
    }

    attack = [factor_phrase[f] for _, f in offense[:3]]
    watch = [risk_phrase[f] for _, f in risks[:3]]

    if opp.three_pct_d > ill.three_pct_o and opp.three_rate_d < ill.three_rate_o:
        attack.append("They give up open looks behind the arc — generate kick-outs off drives.")
    if ill.two_pct_o > opp.two_pct_d:
        attack.append("Interior scoring is a green light; their 2P defense is beatable.")
    if opp.three_rate_o > ill.three_rate_d and opp.three_pct_o >= ill.three_pct_d:
        watch.append(f"{opp.team} shoots a high volume of threes — run shooters off the line.")

    if not attack:
        attack.append("No standout statistical edge — win it with execution and effort.")
    if not watch:
        watch.append("No glaring vulnerability — keep it in the half court and stay disciplined.")

    defend = ["Your defense rates better than their offense — make them earn it in the half court."] \
        if ill.adj_de < opp.adj_oe else \
        ["Their offense is a handful — control tempo and prioritize transition defense."]

    return {
        "Where Illinois can attack": attack,
        "Defensive emphasis": defend,
        "What to watch out for": watch,
    }