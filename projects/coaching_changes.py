"""20 Coaching Changes: does a new head coach make a team better, or was it due to bounce back anyway?

Bad teams fire their coach, and bad teams also improve on their own. So the fair test of a new coach is not "did the team
get better" but "did it get better than teams that were just as bad and kept theirs".
My bets, written before I ran the matched comparison: most of the first-year gain is the bounce any bad team gets, the part
left for the new coach is too small to tell from zero, first-time and second-chance hires do about the same, and clubs fire
coaches for bad luck nearly as readily as for bad play.

Grain: one row per team-season. A change opens season t+1 when the head coach for the opening game differs from the one who
opened season t, so an interim who finishes a year is never the hire unless he also opens the next one.
Base year t gives the record, points and EPA the decision was made on; outcomes are seasons t+1, t+2 and t+3, whoever is
coaching by then.
Match: every change against all seasons (any year) in which a team with a win total within MATCH_WINS and a point margin
within MATCH_PD kept its coach. What is left of the gap in record, margin and EPA inside those windows is removed with a line
fit on the teams that kept their coach. Intervals resample franchises and redo the match each time.
Run: python -m projects.coaching_changes
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from nflan import data, plot
from nflan.stats import boot_r, pythag_wins

OUT = Path(__file__).resolve().parents[1] / "reports" / "20-coaching-changes"
FIRST_HIRE = 2002           # first hiring class studied; its base year is 2001
TRAIN_LAST = 2013           # the held-out test fits on hires through 2013 and scores the later ones
MATCH_WINS, MATCH_PD = 1.5, 3.0      # wins per 17 games, points a game
BAD_LUCK = -2.0             # wins against points, per 17: study 04's cutoff
N_BOOT = 2000
SRC = "Data: nflverse schedules and play-by-play. Chart: Dylan Fanelli"
FRANCHISE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
OUTCOMES = {"w17": "wins per 17 games", "pd": "points a game", "epa": "net EPA per play"}
BASE = ["w17", "pd", "epa"]

# Sean Payton was suspended for 2012 and came back: two opening-day changes in the schedule file that were not hires.
NOT_HIRES = {("NO", 2012), ("NO", 2013)}

# Head coaches in the league before the schedule file starts in 1999 who were hired again after a gap.
HEAD_COACH_BEFORE_1999 = {"Bill Parcells", "Joe Gibbs", "Dennis Erickson", "Art Shell"}

# Side of the ball a hire came up on: the unit he coached or coordinated before he first ran a team. My own coding from
# public biographies, shipped in hires.csv so anyone can check a row. ST = special teams (left out of the split).
DEFENSE = {
    "John Fox", "Tony Dungy", "Marty Schottenheimer", "Marvin Lewis", "Bill Parcells", "Jack Del Rio", "Jim Mora", "Lovie Smith",
    "Romeo Crennel", "Nick Saban", "Mike Nolan", "Dick Jauron", "Rod Marinelli", "Herm Edwards", "Eric Mangini", "Wade Phillips",
    "Mike Tomlin", "Mike Smith", "Jim Schwartz", "Rex Ryan", "Mike Singletary", "Steve Spagnuolo", "Raheem Morris", "Pete Carroll",
    "Ron Rivera", "Leslie Frazier", "Chuck Pagano", "Dennis Allen", "Jeff Fisher", "Greg Schiano", "Gus Bradley", "Mike Pettine",
    "Mike Zimmer", "Dan Quinn", "Todd Bowles", "Jim Tomsula", "Sean McDermott", "Vance Joseph", "Steve Wilks", "Matt Patricia",
    "Mike Vrabel", "Vic Fangio", "Brian Flores", "Brandon Staley", "Robert Saleh", "Matt Eberflus", "Jonathan Gannon", "DeMeco Ryans",
    "Antonio Pierce", "Jerod Mayo", "Mike Macdonald", "Aaron Glenn", "Jesse Minter", "Jeff Hafley"}
SPECIAL = {"John Harbaugh", "Joe Judge"}

# Coaches who left by choice (retired, resigned, took another job or were traded for), keyed by club and the last season
# they opened. Every other change is a firing, which includes contracts not renewed and partings called mutual.
LEFT = {
    ("LV", 2001): "traded to Tampa Bay", ("WAS", 2003): "resigned", ("CLE", 2004): "resigned in season", ("MIA", 2004): "resigned in season",
    ("BUF", 2005): "resigned", ("KC", 2005): "retired", ("NYJ", 2005): "left for Kansas City", ("DAL", 2006): "retired",
    ("MIA", 2006): "left for a college job", ("PIT", 2006): "stepped down", ("ATL", 2007): "left for a college job", ("WAS", 2007): "retired",
    ("IND", 2008): "retired", ("SEA", 2008): "stepped down", ("BUF", 2014): "opted out", ("NYG", 2015): "stepped down",
    ("DEN", 2016): "retired", ("ARI", 2017): "retired", ("LV", 2021): "resigned in season", ("NO", 2021): "stepped down",
    ("TB", 2021): "stepped down", ("PIT", 2025): "stepped down"}

# The 2027 cycle. An opening goes here only from the club's own release: (team, date, "fired" or "left", URL).
OPENINGS_2027: list[tuple[str, str, str, str]] = []
OPENINGS_CHECKED = "2027-01-01"


# --------------------------------------------------------------------------------------------------------------- data
def load_schedule(refresh: bool = False) -> pd.DataFrame:
    g = data._release("schedules", "games.parquet", refresh)
    g = g[g.game_type == "REG"].copy()
    return g.replace({"home_team": FRANCHISE, "away_team": FRANCHISE})


def record(wins, games, ties) -> str:
    """'8-7-1' from wins that count a tie as half."""
    w = wins - ties / 2
    return f"{w:.0f}-{games - w - ties:.0f}" + (f"-{ties:.0f}" if ties else "")


def team_games(g: pd.DataFrame) -> pd.DataFrame:
    """Two rows per game, one for each side."""
    sides = []
    for a, b in (("home", "away"), ("away", "home")):
        s = g[["season", "week", f"{a}_team", f"{a}_score", f"{b}_score", f"{a}_coach", f"{a}_qb_id"]]
        sides.append(s.set_axis(["season", "week", "team", "pf", "pa", "coach", "qb"], axis=1))
    return pd.concat(sides, ignore_index=True).sort_values(["team", "season", "week"]).reset_index(drop=True)


def team_seasons(tg: pd.DataFrame) -> pd.DataFrame:
    """One row per team-season: who coached the opener, and the results of the games played so far."""
    opener = tg.groupby(["team", "season"]).coach.first().rename("coach")
    p = tg[tg.pf.notna()]
    p = p.assign(win=np.select([p.pf > p.pa, p.pf < p.pa], [1.0, 0.0], 0.5))
    t = p.groupby(["team", "season"]).agg(games=("win", "size"), wins=("win", "sum"), ties=("win", lambda s: int((s == 0.5).sum())), pf=("pf", "sum"), pa=("pa", "sum"))
    t["qb"] = p.groupby(["team", "season"]).qb.agg(lambda s: s.mode().iloc[0])      # the quarterback with the most starts
    t = t.join(opener).reset_index()
    t["w17"] = 17 * t.wins / t.games
    t["pd"] = (t.pf - t.pa) / t.games
    t["p17"] = 17 * pythag_wins(t.pf, t.pa, t.games) / t.games
    t["luck17"] = t.w17 - t.p17
    return t


def net_epa(pbp: pd.DataFrame) -> pd.Series:
    """Offensive EPA per run or dropback minus the same allowed, by team-season."""
    d = data.scrimmage(pbp[pbp.season_type == "REG"])
    o = d.groupby(["posteam", "season"]).epa.mean()
    a = d.groupby(["defteam", "season"]).epa.mean()
    s = (o - a.rename_axis(["posteam", "season"])).rename("epa").rename_axis(["team", "season"])
    return s.rename(index=FRANCHISE, level="team")


def pairs(t: pd.DataFrame, years=(1, 2, 3)) -> pd.DataFrame:
    """One row per base season t that has a next opener: whether the coach changed, and the results t+1 to t+3."""
    d = t.copy()
    nx = t[["team", "season", "coach", "qb"]].assign(season=t.season - 1)
    d = d.merge(nx, on=["team", "season"], suffixes=("", "_next"))
    for k in years:
        y = t[["team", "season", *OUTCOMES]].assign(season=t.season - k)
        d = d.merge(y, on=["team", "season"], how="left", suffixes=("", f"_{k}"))
    prev = t[["team", "season", *OUTCOMES]].assign(season=t.season + 1)
    d = d.merge(prev, on=["team", "season"], how="left", suffixes=("", "_prev"))
    d["hire_season"] = d.season + 1
    d["change"] = (d.coach != d.coach_next).astype(int)
    d["qb_change"] = (d.qb != d.qb_next).astype(int)
    skip = [(a, b) in NOT_HIRES for a, b in zip(d.team, d.hire_season)]
    return d[~np.array(skip)].reset_index(drop=True)


def label_hires(d: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Experience, side of the ball and how the last coach left, for the rows with a change."""
    first_open = t.groupby("coach").season.min()
    h = d.coach_next
    d = d.copy()
    seen = h.map(first_open) < d.hire_season
    d["retread"] = np.where(d.change == 1, seen | h.isin(HEAD_COACH_BEFORE_1999), False)
    d["side"] = np.where(h.isin(SPECIAL), "special teams", np.where(h.isin(DEFENSE), "defense", "offense"))
    d["exit"] = [LEFT.get((a, s), "fired") if c else "" for a, s, c in zip(d.team, d.season, d.change)]
    d["fired"] = ((d.change == 1) & (d.exit == "fired")).astype(int)
    return d


# -------------------------------------------------------------------------------------------------------------- match
def neighbours(hit: pd.DataFrame, keep: pd.DataFrame, wins=MATCH_WINS, pd_=MATCH_PD) -> np.ndarray:
    """Changes by kept-coach seasons: True where the record and the margin are both inside the window."""
    return ((np.abs(hit.w17.to_numpy()[:, None] - keep.w17.to_numpy()) <= wins)
            & (np.abs(hit.pd.to_numpy()[:, None] - keep.pd.to_numpy()) <= pd_))


def _line(y, X, w):
    A = np.column_stack([np.ones(len(X)), X])
    s = np.sqrt(w)[:, None]
    return np.linalg.lstsq(A * s, y * s[:, 0], rcond=None)[0]


def matched(hit, keep, col, M=None, wh=None, wk=None, base=BASE, each=False, adjust=True):
    """Mean of (change minus its matched kept-coach seasons) in `col`. wh and wk are bootstrap counts of each row."""
    M = neighbours(hit, keep) if M is None else M
    wh = np.ones(len(hit)) if wh is None else wh
    wk = np.ones(len(keep)) if wk is None else wk
    yh, yk = hit[col].to_numpy(float), keep[col].to_numpy(float)
    okh, okk = ~np.isnan(yh), ~np.isnan(yk)
    wh, wk = wh * okh, wk * okk
    yh, yk = np.where(okh, yh, 0), np.where(okk, yk, 0)
    if adjust:
        b = _line(yk[okk], keep.loc[okk, base].to_numpy(float), wk[okk])
        yh = yh - (b[0] + hit[base].to_numpy(float) @ b[1:])
        yk = yk - (b[0] + keep[base].to_numpy(float) @ b[1:])
    W = M * wk
    n = W.sum(1)
    use = (n > 0) & (wh > 0)
    gap = np.full(len(hit), np.nan)
    gap[use] = yh[use] - (W[use] @ yk) / n[use]
    if each:
        return gap
    return float(np.average(gap[use], weights=wh[use])) if use.any() else np.nan


def lines(Y, X, W):
    """The weighted least-squares line for every bootstrap draw at once. W is draws by rows; returns draws by coefficients."""
    A = np.column_stack([np.ones(len(X)), X])
    k = A.shape[1]
    AA = (W @ (A[:, :, None] * A[:, None, :]).reshape(len(A), k * k)).reshape(-1, k, k)
    return np.linalg.solve(AA, (W @ (A * Y[:, None]))[:, :, None])[:, :, 0]


def matched_draws(hit, keep, col, M, H, K, base=BASE, adjust=True):
    """matched() for every row of the bootstrap counts H (changes) and K (kept-coach seasons)."""
    yh, yk = hit[col].to_numpy(float), keep[col].to_numpy(float)
    okh, okk = ~np.isnan(yh), ~np.isnan(yk)
    hit, keep, yh, yk, M, H, K = hit[okh], keep[okk], yh[okh], yk[okk], M[okh][:, okk].astype(float), H[:, okh], K[:, okk]
    b = lines(yk, keep[base].to_numpy(float), K) if adjust else np.zeros((len(K), 1 + len(base)))
    rh = yh - b[:, :1] - b[:, 1:] @ hit[base].to_numpy(float).T
    rk = yk - b[:, :1] - b[:, 1:] @ keep[base].to_numpy(float).T
    n = K @ M.T
    gap = rh - np.divide((K * rk) @ M.T, n, out=np.zeros_like(n), where=n > 0)
    w = H * (n > 0)
    return (w * gap).sum(1) / np.where(w.sum(1) > 0, w.sum(1), np.nan)


class Boot:
    """Franchise resampling shared by every estimate, so differences between groups are paired."""

    def __init__(self, teams, n=N_BOOT, seed=20):
        self.teams = np.unique(teams)
        rng = np.random.default_rng(seed)
        self.counts = rng.multinomial(len(self.teams), np.ones(len(self.teams)) / len(self.teams), size=n).astype(float)

    def rows(self, teams):
        return self.counts[:, np.searchsorted(self.teams, np.asarray(teams))]

    def matched(self, hit, keep, col, **k):
        M = neighbours(hit, keep, **{a: k.pop(a) for a in ("wins", "pd_") if a in k})
        return matched(hit, keep, col, M, **k), matched_draws(hit, keep, col, M, self.rows(hit.team), self.rows(keep.team), **k)


def tri(pt, draws, nd=3):
    lo, hi = np.nanpercentile(draws, [2.5, 97.5])
    return [round(float(pt), nd), round(float(lo), nd), round(float(hi), nd)]


def regression(d, col, boot, base=BASE, flag="change"):
    """The same question by least squares: the change flag next to the base year's record, margin and EPA."""
    q = d[d[col].notna()]
    X = q[[flag, *base]].to_numpy(float)
    y = q[col].to_numpy(float)
    return _line(y, X, np.ones(len(q)))[1], lines(y, X, boot.rows(q.team))[:, 1]


def firing_model(d, boot):
    """Chance of a firing on points-based wins and on luck (wins above points), both per 17 games: a straight-line model."""
    X, y = d[["p17", "luck17"]].to_numpy(float), d.fired.to_numpy(float)
    return _line(y, X, np.ones(len(d)))[1:], lines(y, X, boot.rows(d.team))[:, 1:]


def held_out(d, col, cut=TRAIN_LAST, n=N_BOOT, seed=20):
    """Does knowing a team changed coaches improve a forecast of next season? Fit on early hires, score the later ones."""
    q = d[d[col].notna()]
    tr, te = q[q.hire_season <= cut], q[q.hire_season > cut]
    fit = lambda cols: _line(tr[col].to_numpy(float), tr[cols].to_numpy(float), np.ones(len(tr)))  # noqa: E731
    err = {}
    for k, cols in (("base", BASE), ("plus", ["change", *BASE])):
        b = fit(cols)
        err[k] = (te[col].to_numpy(float) - b[0] - te[cols].to_numpy(float) @ b[1:]) ** 2
    rng = np.random.default_rng(seed)
    codes, teams = pd.factorize(te.team)
    diff = np.bincount(codes, err["plus"] - err["base"])
    size = np.bincount(codes)
    i = rng.integers(0, len(teams), (n, len(teams)))
    draws = diff[i].sum(1) / size[i].sum(1)
    return {"rmse_without": round(float(np.sqrt(err["base"].mean())), 3), "rmse_with": round(float(np.sqrt(err["plus"].mean())), 3),
            "mse_change": tri(diff.sum() / size.sum(), draws), "test_rows": int(len(te))}


# -------------------------------------------------------------------------------------------------------------- charts
def chart_bounce(f):
    fig, ax = plt.subplots(figsize=(9, 5))
    p = f["path"]
    x = np.arange(len(p["years"]))
    for k, o, c, lab in (("changed", "kept", plot.ACCENT2, "Changed coach"), ("kept", "changed", plot.ACCENT, "Matched teams that kept theirs")):
        ax.plot(x, p[k], color=c, lw=2.4, marker="o", ms=8, markeredgecolor=plot.PLATE, label=lab, zorder=3)
        for i, v, w in zip(x, p[k], p[o]):                # the higher line is labelled above, the lower one below
            ax.text(i, v + (0.16 if v >= w else -0.16), f"{v:.1f}", ha="center", va="bottom" if v >= w else "top", color=c, fontsize=10, fontweight="semibold")
    ax.set_xticks(x)
    ax.set_xticklabels(["Year before\nthe last year", "Last year of\nthe old coach", "Year 1", "Year 2", "Year 3"])
    ax.set_ylabel("Wins per 17 games")
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo - 0.5, hi + 0.5)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower right", fontsize=10)
    plot.finish(fig, ax, "Both groups bounce back", f"Hires from {FIRST_HIRE} to {f['last_full']}, each matched to teams with the same record and margin", OUT / "bounce.png", SRC)


def _forest(ax, rows, fmt):
    for i, (lab, v, c) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot(v[1:], [y, y], color=c, lw=2.4, solid_capstyle="round", zorder=3)
        ax.scatter([v[0]], [y], s=62, color=c, edgecolor=plot.PLATE, lw=1.4, zorder=4)
        ax.text(v[2] + 0.06, y, fmt.format(v[0]), va="center", fontsize=9.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.axvline(0, color=plot.INK, lw=1)
    ax.grid(axis="y", visible=False)
    lo, hi = ax.get_xlim()
    ax.set_xlim(lo, hi + 0.06 * (hi - lo))


def chart_splits(f):
    fig, ax = plt.subplots(figsize=(9, 5.4))
    e, s = f["effect"], f["splits"]
    rows = [("All changes, year 1", e["w17"]["1"], plot.ACCENT2), ("All changes, year 2", e["w17"]["2"], plot.ACCENT2), ("All changes, year 3", e["w17"]["3"], plot.ACCENT2)]
    rows += [(f"{k[0].upper()}{k[1:]}, year 1 ({s[k]['n']})", s[k]["w17"], plot.ACCENT) for k in s]
    _forest(ax, rows, "{:+.2f}")
    ax.set_xlabel("Wins per 17 games against matched teams that kept their coach (95% interval)")
    plot.finish(fig, ax, "What the new coach adds", "Number of hires in brackets; intervals resample franchises", OUT / "splits.png", SRC)


def chart_firings(f, d):
    fig, ax = plt.subplots(figsize=(9, 6))
    q = d[d.hire_season <= f["last_hire"]]
    k, h = q[q.change == 0], q[q.fired == 1]
    ax.scatter(k.p17, k.w17, s=16, color=plot.SOFT, alpha=0.35, label="Kept the coach", zorder=2)
    ax.scatter(h.p17, h.w17, s=34, color=plot.ACCENT2, edgecolor=plot.PLATE, lw=0.7, label="Fired the coach", zorder=3)
    ax.plot([0, 17], [0, 17], color=plot.INK, lw=1)
    ax.text(15.9, 14.2, "record = points", fontsize=9, color=plot.MUTED, ha="right", va="top")
    named = [h[(h.team == r["team"]) & (h.season == r["season"])].iloc[0] for r in f["firings"]["unluckiest"][:4]]
    for r, x in zip(f["firings"]["unluckiest"][:5], named):
        crowded = any(0 < o.p17 - x.p17 < 1.5 and abs(o.w17 - x.w17) < 0.6 for o in named)       # a labelled dot just to the right
        ax.annotate(f"{r['team']} {r['season']}", (x.p17, x.w17), xytext=(7, -10 if crowded else 0), textcoords="offset points", fontsize=8.5, va="center",
                    bbox=dict(facecolor=plot.PLATE, edgecolor="none", pad=0.8, alpha=0.85), zorder=4)
    ax.set_xlabel("Wins the point margin says they earned, per 17 games")
    ax.set_ylabel("Wins they had, per 17 games")
    ax.set_xlim(0, 16)
    ax.set_ylim(-0.5, 17)
    ax.legend(loc="upper left", fontsize=10)
    plot.finish(fig, ax, "Who gets fired", f"Every team-season, {FIRST_HIRE - 1}-{f['last_hire'] - 1}; below the line, the record was worse than the scoring", OUT / "firings.png", SRC)


# ---------------------------------------------------------------------------------------------------------------- main
def split_rows(full, keep, boot):
    """Year-1 effect by kind of hire. Quarterback groups are matched inside the group, because a new passer moves results too."""
    hit = full[full.change == 1]
    kinds = {"first-time coach": (hit[~hit.retread], keep), "second-chance coach": (hit[hit.retread], keep),
             "offensive background": (hit[hit.side == "offense"], keep), "defensive background": (hit[hit.side == "defense"], keep),
             "new quarterback too": (hit[hit.qb_change == 1], keep[keep.qb_change == 1]), "same quarterback": (hit[hit.qb_change == 0], keep[keep.qb_change == 0])}
    rows, draws = {}, {}
    for k, (h, kp) in kinds.items():
        rows[k] = {"n": int(len(h)), "matched": int((neighbours(h, kp).sum(1) > 0).sum())}
        for c, nd in (("w17", 2), ("pd", 2), ("epa", 3)):
            pt, b = boot.matched(h, kp, f"{c}_1")
            rows[k][c] = tri(pt, b, nd)
            draws[k, c] = (pt, b)
    gaps = {}
    for a, b in (("first-time coach", "second-chance coach"), ("offensive background", "defensive background"), ("new quarterback too", "same quarterback")):
        gaps[f"{a} minus {b}"] = tri(draws[a, "w17"][0] - draws[b, "w17"][0], draws[a, "w17"][1] - draws[b, "w17"][1], 2)
    return rows, gaps


def spread(full, keep, boot):
    """Are new coaches a wider gamble? The spread of year-1 results around the same-record expectation, hires against keepers."""
    b = _line(keep.w17_1.to_numpy(float), keep[BASE].to_numpy(float), np.ones(len(keep)))
    res = full.w17_1 - b[0] - full[BASE].to_numpy(float) @ b[1:]
    c = full.change.to_numpy() == 1
    sd = lambda r, w: np.sqrt(np.average((r - np.average(r, weights=w)) ** 2, weights=w))  # noqa: E731
    r = res.to_numpy()
    W = boot.rows(full.team)
    diff = np.array([sd(r[c], w[c]) - sd(r[~c], w[~c]) for w in W])
    one = np.ones(len(r))
    return {"sd_changed": round(float(sd(r[c], one[c])), 2), "sd_kept": round(float(sd(r[~c], one[~c])), 2),
            "difference": tri(sd(r[c], one[c]) - sd(r[~c], one[~c]), diff, 2)}


def main():
    plot.style()
    OUT.mkdir(parents=True, exist_ok=True)
    from projects.in_season_snippets import completed_weeks
    cur = data.latest_season_available()
    cols = ["season", "season_type", "week", "game_id", "posteam", "defteam", "play_type", "down", "epa", "home_team", "away_team"]
    pbp = data.load_pbp(range(FIRST_HIRE - 1, cur + 1), columns=cols)
    now = pbp[(pbp.season == cur) & (pbp.season_type == "REG")]
    week = max(completed_weeks(now))
    pbp = pbp[(pbp.season < cur) | (pbp.week <= week)]
    sched = load_schedule(refresh=True)
    tg = team_games(sched[sched.season >= 1999])
    tg.loc[(tg.season == cur) & (tg.week > week), ["pf", "pa"]] = np.nan
    t = team_seasons(tg)
    t = t.merge(net_epa(pbp).reset_index(), on=["team", "season"], how="left")
    done = sched[sched.season == cur].result.notna().all()                 # the season in progress is not an outcome yet
    last_full = cur if done else cur - 1
    d = label_hires(pairs(t), t)
    d = d[d.hire_season >= FIRST_HIRE].reset_index(drop=True)
    part = d.hire_season > last_full
    for k in (1, 2, 3):                                                   # blank every outcome that is not a finished season
        d.loc[d.season + k > last_full, [f"{c}_{k}" for c in OUTCOMES]] = np.nan
    full = d[~part].reset_index(drop=True)
    hit, keep = full[full.change == 1], full[full.change == 0]
    boot = Boot(full.team)
    M = neighbours(hit, keep)
    f = {"first_hire": FIRST_HIRE, "last_full": int(last_full), "last_hire": int(d.hire_season.max()), "current_season": int(cur), "through_week": int(week),
         "changes": int(d.change.sum()), "changes_scored": int(len(hit)), "kept_scored": int(len(keep)), "matched": int((M.sum(1) > 0).sum()),
         "controls_per_change": round(float(np.median(M.sum(1)[M.sum(1) > 0])), 0), "changes_per_year": round(float(d.groupby("hire_season").change.sum().mean()), 1),
         "pulled": pd.Timestamp.today().date().isoformat(), "boot": N_BOOT, "match_wins": MATCH_WINS, "match_pd": MATCH_PD,
         "unmatched": [f"{r.team} {r.season} ({record(r.wins, r.games, r.ties)})" for r in hit[M.sum(1) == 0].itertuples()]}

    # the raw story, the matched story, and what is left
    raw = {}
    for c, nd in (("w17", 2), ("pd", 2), ("epa", 3)):
        W = boot.rows(hit.team)
        ch = (hit[f"{c}_1"] - hit[c]).to_numpy(float)
        raw[c] = tri(ch.mean(), (W @ ch) / W.sum(1), nd)
    f["raw_change_year1"] = raw
    f["improved_share"] = round(float((hit.w17_1 > hit.w17).mean()), 3)
    eff, reg = {}, {}
    for c, nd in (("w17", 2), ("pd", 2), ("epa", 3)):
        eff[c], reg[c] = {}, {}
        for k in (1, 2, 3):
            eff[c][str(k)] = tri(*boot.matched(hit, keep, f"{c}_{k}"), nd)
            reg[c][str(k)] = tri(*regression(full, f"{c}_{k}", boot), nd)
    f["effect"], f["regression"] = eff, reg
    se = (eff["w17"]["1"][2] - eff["w17"]["1"][1]) / 3.92
    f["smallest_detectable_wins"] = round(2.8 * se, 1)
    f["before"] = {c: tri(*boot.matched(hit, keep, f"{c}_prev"), 2) for c in ("w17", "pd")}          # year t-1: should be near zero
    f["balance"] = {c: tri(*boot.matched(hit, keep, c, adjust=False), 2) for c in ("w17", "pd")}
    f["n_by_year"] = {str(k): int(hit[f"w17_{k}"].notna().sum()) for k in (1, 2, 3)}

    # the same teams followed for five seasons, hires with three finished years, and the average of their matched teams
    three = hit[hit.w17_3.notna() & hit.w17_prev.notna()]
    k3 = keep[keep.w17_3.notna() & keep.w17_prev.notna()]
    M3 = neighbours(three, k3)
    use = M3.sum(1) > 0
    yrs = ["w17_prev", "w17", "w17_1", "w17_2", "w17_3"]
    f["path"] = {"years": yrs, "n": int(use.sum()), "changed": [round(float(three[c][use].mean()), 2) for c in yrs],
                 "kept": [round(float(((M3[use] @ k3[c].to_numpy(float)) / M3[use].sum(1)).mean()), 2) for c in yrs]}
    f["bounce_share"] = round(float((f["path"]["kept"][2] - f["path"]["kept"][1]) / (f["path"]["changed"][2] - f["path"]["changed"][1])), 3)

    f["splits"], f["split_gaps"] = split_rows(full, keep, boot)
    f["spread"] = spread(full, keep, boot)
    # still there: the coach who opened year 1 also opens year 2 and year 3
    op = t.set_index(["team", "season"]).coach
    lasts = {}
    for k in (2, 3):
        q = d[(d.change == 1) & (d.hire_season + k - 1 <= cur)]
        lasts[str(k)] = {"share": round(float(np.mean([op.get((r.team, r.hire_season + k - 1)) == r.coach_next for r in q.itertuples()])), 3), "n": int(len(q))}
    f["still_there"] = lasts

    rob = [("main: matched within 1.5 wins and 3 points, line adjusted", eff["w17"]["1"], int(len(hit)))]
    def add(name, h, k, **kw):
        rob.append((name, tri(*boot.matched(h, k, "w17_1", **kw), 2), int(len(h))))
    add("no line adjustment", hit, keep, adjust=False)
    add("tighter match: 1 win and 2 points", hit, keep, wins=1.0, pd_=2.0)
    add("wider match: 2.5 wins and 5 points", hit, keep, wins=2.5, pd_=5.0)
    add("year before also held fixed", hit[hit.w17_prev.notna()], keep[keep.w17_prev.notna()], base=[*BASE, "w17_prev", "pd_prev"])
    add("firings only", hit[hit.fired == 1], keep)
    add("coaches who left by choice", hit[hit.fired == 0], keep)
    add("losing teams only (under 8.5 wins)", hit[hit.w17 < 8.5], keep[keep.w17 < 8.5])
    add(f"hires {FIRST_HIRE}-{TRAIN_LAST}", hit[hit.hire_season <= TRAIN_LAST], keep[keep.hire_season <= TRAIN_LAST])
    add(f"hires {TRAIN_LAST + 1}-{last_full}", hit[hit.hire_season > TRAIN_LAST], keep[keep.hire_season > TRAIN_LAST])
    rob.append(("least squares on every team-season", reg["w17"]["1"], int(len(full))))
    f["robustness"] = [{"version": a, "effect": b, "n": n} for a, b, n in rob]
    pd.DataFrame([{"version": a, "wins_per_17": b[0], "low": b[1], "high": b[2], "changes_or_rows": n} for a, b, n in rob]).to_csv(OUT / "robustness.csv", index=False)
    f["held_out"] = {"train": f"{FIRST_HIRE}-{TRAIN_LAST}", "test": f"{TRAIN_LAST + 1}-{last_full}", "w17": held_out(full, "w17_1"), "pd": held_out(full, "pd_1")}

    # firings: bad play or bad luck?
    b, draws = firing_model(d[(d.change == 0) | (d.fired == 1)], Boot(d.team))
    fired = d[d.fired == 1]
    low = fired[fired.luck17 <= BAD_LUCK]
    unl = full[(full.luck17 <= BAD_LUCK)]
    kept_unl, fired_unl = unl[unl.change == 0], unl[unl.fired == 1]
    rate = lambda q: round(float(q.fired.mean()), 3)  # noqa: E731
    e = d[(d.change == 0) | (d.fired == 1)]
    f["firings"] = {
        "n": int(len(fired)), "left_by_choice": int(((d.change == 1) & (d.fired == 0)).sum()),
        "per_points_win": tri(b[0], draws[:, 0]), "per_luck_win": tri(b[1], draws[:, 1]), "luck_over_points": tri(b[1] / b[0], draws[:, 1] / draws[:, 0], 2),
        "cutoff": BAD_LUCK, "unlucky": int(len(low)), "unlucky_share": round(len(low) / len(fired), 3),
        "positive_margin": int((fired.pd > 0).sum()), "positive_epa": int((fired.epa > 0).sum()),
        "rate_unlucky": rate(e[e.luck17 <= BAD_LUCK]), "rate_rest": rate(e[e.luck17 > BAD_LUCK]),
        "unluckiest": [{"team": r.team, "season": int(r.season), "coach": r.coach, "record": record(r.wins, r.games, r.ties), "earned": round(float(r.p17 * r.games / 17), 1),
                        "margin": round(float(r.pd), 1)} for r in low.sort_values("luck17").head(8).itertuples()],
        "after": {"fired_n": int(len(fired_unl)), "fired_gain": round(float((fired_unl.w17_1 - fired_unl.w17).mean()), 2),
                  "kept_n": int(len(kept_unl)), "kept_gain": round(float((kept_unl.w17_1 - kept_unl.w17).mean()), 2),
                  "effect": tri(*boot.matched(fired_unl, keep, "w17_1"), 2)}}

    # the class in its first season, and every team as the 2027 cycle opens
    line = _line(keep.w17_1.to_numpy(float), keep[BASE].to_numpy(float), np.ones(len(keep)))
    new = d[part & (d.change == 1)].merge(t[t.season == cur][["team", "w17", "pd", "epa", "luck17", "games", "wins", "ties"]], on="team", suffixes=("", "_now"))
    new["expected"] = line[0] + new[BASE].to_numpy(float) @ line[1:]
    new["over"] = new.w17_now - new.expected
    f["class_now"] = [{"team": r.team, "coach": r.coach_next, "record": record(r.wins_now, r.games_now, r.ties_now), "last_year": round(float(r.w17), 1), "expected": round(float(r.expected), 1),
                       "pace": round(float(r.w17_now), 1), "over": round(float(r.over), 1)} for r in new.sort_values("over", ascending=False).itertuples()]
    f["class_over_mean"] = round(float(new.over.mean()), 2)
    n = t[t.season == cur].copy()
    n["luck"] = n.wins - n.p17 * n.games / 17
    n["earned"] = n.wins - n.luck
    n["fire_rate_for_record"] = [round(float(e[(e.w17 - w).abs() <= 1].fired.mean()), 3) for w in n.w17]
    n = n.sort_values("luck")
    n[["team", "coach", "games", "wins", "earned", "luck", "pd", "epa", "fire_rate_for_record"]].round({"earned": 1, "luck": 1, "pd": 1, "epa": 3}).to_csv(OUT / f"teams_{cur}.csv", index=False)
    f["unlucky_now"] = [{"team": r.team, "record": record(r.wins, r.games, r.ties), "earned": round(float(r.earned), 1), "luck": round(float(r.luck), 1), "margin": round(float(r.pd), 1)} for r in n.head(4).itertuples()]
    f["openings_2027"] = [dict(zip(("team", "date", "how", "source"), o)) for o in OPENINGS_2027]
    f["openings_checked"] = OPENINGS_CHECKED

    # every hire, with its own gap to matched teams: a record, not a ranking (one or three seasons of one team)
    own = hit[["team", "season"]].assign(**{f"over_match_{k}": matched(hit, keep, f"w17_{k}", each=True) for k in (1, 2, 3)})
    h = d[d.change == 1].merge(own, on=["team", "season"], how="left", validate="1:1")
    out = h[["hire_season", "team", "coach", "exit", "coach_next", "retread", "side", "qb_change", "w17", "p17", "luck17", "pd", "epa", "w17_1", "w17_2", "w17_3", "over_match_1", "over_match_2", "over_match_3"]]
    out = out.rename(columns={"coach": "old_coach", "coach_next": "new_coach", "retread": "been_head_coach", "side": "background"})
    out.sort_values(["hire_season", "team"]).round(2).to_csv(OUT / "hires.csv", index=False)
    q = h[h.over_match_1.notna() & h.over_match_2.notna()]
    f["year1_vs_year2"] = [round(v, 2) for v in boot_r(q.over_match_1, q.over_match_2, q.team)]

    (OUT / "findings.json").write_text(json.dumps(f, indent=2))
    chart_bounce(f)
    chart_splits(f)
    chart_firings(f, d)
    print(json.dumps({k: v for k, v in f.items() if k not in ("path",)}, indent=1))


if __name__ == "__main__":
    main()
