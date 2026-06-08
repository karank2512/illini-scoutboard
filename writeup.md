# Illini ScoutBoard - Coaching-Facing Write-Up

## The problem
Game-week opponent prep is fragmented. A staffer pulls efficiency from one site,
four factors from another, shooting splits from a third, and player usage from a
fourth and then mentally fuses it into "here's how we attack them." That synthesis
is slow, hard to standardize across a 30+ game season, and lives in one person's
head. ScoutBoard turns that synthesis into a repeatable, one-screen product.

## What it does
Select Illinois and an opponent. You get:
- A **Matchup Advantage Score** (−100 to +100) from Illinois' perspective.
- A **team comparison**: efficiency, tempo, and all four factors (offense/defense).
- A **four-factor edge radar** showing where Illinois wins or loses the style battle.
- **Game-plan bullets**: where to attack, what to emphasize defensively, what to fear.
- An **opponent watchlist** of the players who drive their efficiency.

## What data it uses
Free, public sources only like BartTorvik, Sports Reference (College Basketball),
NCAA public stats, Basketball Reference. **No paid data, no paywall bypassing.**
The app ships with three load paths: a CSV upload (the dependable path for real
numbers), a best-effort live BartTorvik pull, and built-in sample data so it
always runs in a meeting even with no Wi-Fi.

## How it was built
- **Python + Streamlit** for a fast, shareable local app.
- **pandas / numpy** for data handling.
- **scikit-learn** (`StandardScaler`) to standardize every metric against the
  loaded field of teams so "good" is defined by this season's data, not by
  arbitrary thresholds.
- **plotly** for the gauge, grouped bars, and four-factor radar.
- Clean module separation: data -> features -> model -> visualization.

The scoring model is deliberately transparent. The backbone (65%) is the
difference in adjusted efficiency margin which is the single best public predictor of
who wins. The remaining 35% is the four-factor *style* matchup, weighted the
classic way (Shooting .40, Turnovers .25, Rebounding .20, Free Throws .15),
scoring both ends of the floor. Every component contribution is shown in points,
so the staff can audit the number instead of trusting it blindly.

## Why it's useful to a GM / coaching staff
- **Speed**: replaces an hour of tab-juggling with a 30-second read.
- **Standardization**: every opponent is scouted the same way, all season.
- **Interpretability**: the score comes with its own explanation and coaches can
  defend or override it because they can see the inputs.
- **Actionability**: it ends on bullets a staff can put on a scouting card, not
  just numbers.
- **Roster/transfer-portal lens**: because it's pool-relative, the same engine
  can rank how a target's profile would shift Illinois' edges.

## How Illinois would use it before a game
1. **Sunday**: load the current pool (CSV export of the latest public stats).
2. **Pick the opponent**: read the Matchup Advantage Score and the breakdown to
   frame the week ("we're +28, our edge is on the glass and at the rim").
3. **Build the card**: pull the game-plan bullets and watchlist directly into the
   scouting report; pair with film to confirm the tendencies.
4. **Practice focus**: the largest *risk* edge tells the staff what to rep on
   defense; the largest *attack* edge tells them what actions to script on offense.
5. **In-game reference**: keep the four-factor read handy for adjustments.

## Honest limitations
- It's a tempo-free, season-aggregate view but it doesn't capture lineup-specific
  matchups, injuries, or recent form unless your data reflects them.
- Live scraping is unreliable by design (Cloudflare); CSV is the trustworthy path.
- It's decision *support*. Film and coaching judgment still own the final call.