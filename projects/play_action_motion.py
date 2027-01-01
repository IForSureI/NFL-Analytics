"""19 Play Action and Motion: are they worth it, and do they hold when a team uses them more?

Three questions, on FTN charting (2022 on) joined to nflverse play-by-play:
  1. What does a play fake, or motion before the snap, add in EPA and success once down, distance, field position, score,
     clock, personnel, the quarterback and the defense are held fixed?
  2. Does the gain shrink as a team uses it more (diminishing returns), across team-seasons and inside a game?
  3. Does play action need an effective run game (the old "establish the run" question)?
My bets, written before I ran the controlled models: play action keeps most of its raw edge, the edge shrinks with use, it does
not need a good run game, and motion is worth a little on passes and nothing on runs.

Definitions. A dropback is a called pass: throws, sacks and scrambles. The play-action sample leaves out run-pass options (the
quarterback reads a defender, so the fake is not a call), screens and trick plays; robustness rows put the first two back.
FTN's motion flag means motion on the play before or at the snap, so it cannot tell a shift from motion at the snap.
FTN almost never marks a 2022 scramble as play action (2%, against 20-30% of scrambles from 2023), so 2022 scrambles are out.

Model. Outcome and play-call flag are each stripped of the controls and of quarterback-season and defense-season averages
(Frisch-Waugh), then regressed; standard errors are clustered by game for the average edge and by franchise for anything that
depends on how a team plays. Usage and run-game numbers for a play come from the team's OTHER games that season.
Run: python -m projects.play_action_motion
"""
from __future__ import annotations

import datetime as dt
import json
import re
import urllib.error
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import sparse
from scipy import stats as sps

from nflan import data, plot

warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)
OUT = Path(__file__).resolve().parents[1] / "reports" / "19-play-action-motion"
FIRST = 2022
TRAIN_LAST = 2023           # the held-out test fits on 2022-2023 and scores later seasons
SRC = "Data: nflverse play-by-play; FTN Data via nflverse. Chart: Dylan Fanelli"
GAME_BINS = ((0, 2, "1st-3rd"), (3, 5, "4th-6th"), (6, 99, "7th on"))
PBP = ["game_id", "play_id", "season", "season_type", "week", "posteam", "defteam", "home_team", "play_type", "down", "ydstogo",
       "yardline_100", "score_differential", "qtr", "half_seconds_remaining", "wp", "epa", "success", "qb_dropback", "sack",
       "qb_scramble", "interception", "yards_gained", "air_yards", "pass_attempt", "id", "passer_player_id"]
FTN = ["nflverse_game_id", "nflverse_play_id", "qb_location", "is_motion", "is_play_action", "is_screen_pass", "is_rpo", "is_trick_play"]


# --------------------------------------------------------------------------------------------------------------- data
def load_ftn(seasons, refresh_current: int | None = None) -> pd.DataFrame:
    """FTN charting via nflverse (CC-BY-SA 4.0), one row per play."""
    return pd.concat([data._release("ftn_charting", f"ftn_charting_{s}.parquet", s == refresh_current)[FTN] for s in seasons], ignore_index=True)


def load_personnel(seasons) -> pd.DataFrame:
    """Offensive personnel from nflverse participation. A season not posted yet (the one in progress) is skipped."""
    frames = []
    for s in seasons:
        try:
            path = data._fetch(f"{data.BASE}/pbp_participation/pbp_participation_{s}.parquet", data.DATA_DIR / f"participation_{s}.parquet")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            continue
        frames.append(pd.read_parquet(path, columns=["nflverse_game_id", "play_id", "offense_personnel"]))
    return pd.concat(frames, ignore_index=True).rename(columns={"nflverse_game_id": "game_id"})


def personnel_group(s) -> str:
    """'1 RB, 2 TE, 2 WR' -> '12'. Fullbacks count as backs, groupings outside 1-2 backs and 1-3 tight ends are 'other'."""
    if not isinstance(s, str) or not s:
        return "unknown"
    n = {pos: int(k) for k, pos in re.findall(r"(\d+) ([A-Z]+)", s)}
    code = f"{n.get('RB', 0) + n.get('FB', 0)}{n.get('TE', 0)}"
    return code if code in {"11", "12", "13", "21", "22", "10"} else "other"


def build(pbp: pd.DataFrame, ftn: pd.DataFrame, pers: pd.DataFrame) -> pd.DataFrame:
    """One row per regular-season run or dropback with its charting, the situation buckets and the sample flags."""
    d = pbp[(pbp.season_type == "REG") & pbp.play_type.isin(["run", "pass"]) & pbp.epa.notna() & pbp.down.notna()]
    d = d.merge(ftn, left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "nflverse_play_id"], how="left", validate="1:1")
    d["charted"] = d.is_motion.notna()
    for c in ("is_motion", "is_play_action", "is_screen_pass", "is_rpo", "is_trick_play"):
        d[c] = d[c].eq(True).astype(int)
    d = d.merge(pers, on=["game_id", "play_id"], how="left")
    d["pers"] = d.offense_personnel.map(personnel_group)
    d["qb"] = d.passer_player_id.fillna(d.id).fillna(d.posteam)
    d["dropback"] = (d.qb_dropback == 1).astype(int)
    d["ok"] = d.charted & (d.is_trick_play == 0) & ~((d.season == 2022) & (d.qb_scramble == 1))
    d["pa_ok"] = d.ok & (d.dropback == 1) & (d.is_rpo == 0) & (d.is_screen_pass == 0)
    d["team_season"] = d.posteam + d.season.astype(str)
    d["def_season"] = d.defteam + d.season.astype(str)
    d["qb_season"] = d.qb + d.posteam + d.season.astype(str)
    d["explosive"] = (d.yards_gained >= 20).astype(int)
    return d.sort_values(["game_id", "play_id"]).reset_index(drop=True)


def controls(d: pd.DataFrame, personnel=True) -> np.ndarray:
    """Situation dummies: down by distance, field position, score, quarter with the two-minute window, win probability, home."""
    dist = pd.cut(d.ydstogo, [0, 1, 3, 6, 9, 10, 15, 99], labels=False)
    cols = [pd.get_dummies(d.down.astype(int).astype(str) + "_" + dist.astype(str)),
            pd.get_dummies(pd.cut(d.yardline_100, [0, 5, 10, 20, 35, 50, 65, 80, 90, 99], labels=False)),
            pd.get_dummies(pd.cut(d.score_differential, [-99, -17, -9, -4, -1, 0, 3, 8, 16, 99], labels=False)),
            pd.get_dummies(d.qtr.astype(int).astype(str) + "_" + (d.half_seconds_remaining <= 120).astype(int).astype(str))]
    wp = d.wp.fillna(0.5)
    num = pd.DataFrame({"wp": wp, "wp2": wp ** 2, "togo": d.ydstogo, "yl": d.yardline_100, "sd": d.score_differential,
                        "home": (d.posteam == d.home_team).astype(float)})
    cols.append(num)
    if personnel:
        cols.append(pd.get_dummies(d.pers))
    return np.column_stack([c.to_numpy(float) for c in cols])


# -------------------------------------------------------------------------------------------------------------- model
def demean(M: np.ndarray, groups) -> np.ndarray:
    """Every column minus its group mean."""
    c = pd.factorize(np.asarray(groups))[0]
    G = sparse.csr_matrix((np.ones(len(c)), (c, np.arange(len(c)))))
    return M - ((G @ M) / np.asarray(G.sum(1)))[c]


def strip(M: np.ndarray, X: np.ndarray, fes: list) -> np.ndarray:
    """Residuals of every column of M on the controls and the fixed effects: the first set of effects is taken out as group
    means, the others go in as dummies, so the answer is exact."""
    k = M.shape[1]
    D = [pd.get_dummies(pd.Series(np.asarray(f))).to_numpy(float) for f in fes[1:]]
    Z = demean(np.column_stack([M, X, *D]), fes[0])
    A, B = Z[:, :k], Z[:, k:]
    B = B[:, B.std(0) > 1e-9]
    B = B / B.std(0)
    return A - B @ (np.linalg.pinv(B.T @ B, rcond=1e-9, hermitian=True) @ (B.T @ A))


def ols(y: np.ndarray, D: np.ndarray, cl) -> tuple[np.ndarray, np.ndarray, int]:
    """Coefficients, cluster-robust covariance and the number of clusters, on columns already stripped of controls."""
    D = D.reshape(len(y), -1)
    XtX = np.linalg.pinv(D.T @ D)
    b = XtX @ D.T @ y
    e = y - D @ b
    g = pd.factorize(cl)[0]
    S = np.column_stack([np.bincount(g, D[:, j] * e) for j in range(D.shape[1])])
    G = len(S)
    return b, XtX @ (S.T @ S) @ XtX * G / (G - 1), G


def iv(b, se, G, nd=4) -> list:
    t = sps.t.ppf(0.975, G - 1)
    return [round(float(b), nd), round(float(b - t * se), nd), round(float(b + t * se), nd)]


def edge(d: pd.DataFrame, flag: str, out: str = "epa", who: str = "qb_season", X=None, scale: float = 1.0) -> list:
    """The adjusted difference between plays with and without the flag, [estimate, low, high], clustered by game."""
    X = controls(d) if X is None else X
    Z = strip(np.column_stack([d[out].astype(float), d[flag].astype(float)]), X, [d[who], d.def_season])
    b, V, G = ols(Z[:, 0], Z[:, 1], d.game_id)
    return iv(scale * b[0], scale * np.sqrt(V[0, 0]), G)


def other_games(d: pd.DataFrame, value: str) -> pd.Series:
    """A team-season's mean of a column over its other games: the number for a play never includes its own game."""
    g = d.groupby(["team_season", "game_id"])[value].agg(["sum", "count"])
    t = g.groupby("team_season").transform("sum")
    return ((t["sum"] - g["sum"]) / (t["count"] - g["count"])).rename(value)


def interaction(d: pd.DataFrame, flag: str, mod: str, per: float, cl: str = "posteam", X=None) -> dict:
    """How the flag's edge changes per `per` units of a moderator. The moderator itself is a control."""
    k = d[mod].notna()
    d = d[k]
    X = controls(d) if X is None else X[k.to_numpy()]
    m = (d[mod] - d[mod].mean()).to_numpy(float) / per
    f = d[flag].to_numpy(float)
    Z = strip(np.column_stack([d.epa, f, f * m]), np.column_stack([X, m]), [d.qb_season, d.def_season])
    b, V, G = ols(Z[:, 0], Z[:, 1:], d[cl])
    return {"slope": iv(b[1], np.sqrt(V[1, 1]), G), "p": round(float(2 * sps.t.sf(abs(b[1]) / np.sqrt(V[1, 1]), G - 1)), 3),
            "per": per, "sd_moderator": round(float(d[mod].std()), 4), "clusters": G, "n": int(len(d))}


def edge_by_bin(d: pd.DataFrame, flag: str, bins: pd.Series, X=None) -> list:
    """The adjusted edge inside each level of a label, one model."""
    k = bins.notna()
    d, b_ = d[k], bins[k].astype(str)
    X = controls(d) if X is None else X[k.to_numpy()]
    levels = sorted(b_.unique())
    L = np.column_stack([(b_ == v).to_numpy(float) for v in levels])
    f = d[flag].to_numpy(float)[:, None]
    Z = strip(np.column_stack([d.epa, L * f]), np.column_stack([X, L[:, 1:]]), [d.qb_season, d.def_season])
    b, V, G = ols(Z[:, 0], Z[:, 1:], d.game_id)
    return [{"bin": v, "edge": iv(b[i], np.sqrt(V[i, i]), G), "plays": int(((b_ == v) & (d[flag] == 1)).sum())} for i, v in enumerate(levels)]


def held_out(d: pd.DataFrame, flag: str, who: str, X: np.ndarray, n: int = 1000) -> dict:
    """Fit the edge on the first seasons and score the later ones: how much squared error does knowing the flag remove?"""
    tr = (d.season <= TRAIN_LAST).to_numpy()
    parts = {}
    for name, k in (("train", tr), ("test", ~tr)):
        q = d[k]
        Z = strip(np.column_stack([q.epa, q[flag].astype(float)]), X[k], [q[who], q.def_season])
        parts[name] = (Z, q.game_id)
    (A, ga), (B, gb) = parts["train"], parts["test"]
    ba, Va, Ga = ols(A[:, 0], A[:, 1], ga)
    bb, Vb, Gb = ols(B[:, 0], B[:, 1], gb)
    gain = B[:, 0] ** 2 - (B[:, 0] - ba[0] * B[:, 1]) ** 2
    G = pd.factorize(gb)[0]
    s, w = np.bincount(G, gain), np.bincount(G).astype(float)
    rng = np.random.default_rng(19)
    i = rng.integers(0, len(s), (n, len(s)))
    bs = 1e4 * (s[i].sum(1) / w[i].sum(1)) / np.mean(B[:, 0] ** 2)
    return {"train_edge": iv(ba[0], np.sqrt(Va[0, 0]), Ga), "test_edge": iv(bb[0], np.sqrt(Vb[0, 0]), Gb),
            "test_r2_x10000": [round(float(v), 2) for v in (1e4 * gain.mean() / np.mean(B[:, 0] ** 2), *np.percentile(bs, [2.5, 97.5]))]}


def team_edges(d: pd.DataFrame, flag: str, X: np.ndarray) -> pd.DataFrame:
    """Each team-season's own adjusted edge, its standard error, and the same on odd and even weeks."""
    Z = strip(np.column_stack([d.epa, d[flag].astype(float)]), X, [d.qb_season, d.def_season])
    q = d[["season", "posteam", "week"]].assign(y=Z[:, 0], f=Z[:, 1], raw=d[flag].to_numpy(), fy=Z[:, 0] * Z[:, 1], ff=Z[:, 1] ** 2)
    q["odd"] = q.week % 2
    g = q.groupby(["season", "posteam"])
    t = g.agg(plays=("raw", "size"), used=("raw", "sum"), fy=("fy", "sum"), ff=("ff", "sum"))
    t["rate"], t["edge"] = t.used / t.plays, t.fy / t.ff
    t["se"] = np.sqrt(np.var(Z[:, 0]) / t.ff)
    h = q.groupby(["season", "posteam", "odd"])[["fy", "ff"]].sum()
    h = (h.fy / h.ff).unstack("odd")
    t["edge_odd"], t["edge_even"] = h[1], h[0]
    return t.drop(columns=["fy", "ff"]).reset_index()


def true_sd(edge_, se) -> float:
    """Spread of real team edges once sampling noise is taken out (method of moments, floored at zero)."""
    w = 1 / np.asarray(se) ** 2
    e = np.asarray(edge_)
    return float(np.sqrt(max(np.average((e - np.average(e, weights=w)) ** 2, weights=w) - len(e) / w.sum(), 0)))


def boot_cor(x, y, groups, n=2000):
    from nflan.stats import boot_r
    return [round(v, 2) for v in boot_r(x, y, groups, n)]


def next_season(t: pd.DataFrame, cols) -> pd.DataFrame:
    n = t[["season", "posteam", *cols]].assign(season=t.season - 1)
    return t.merge(n, on=["season", "posteam"], suffixes=("", "_next"))


def run_state(d: pd.DataFrame) -> pd.DataFrame:
    """For every play, the offense's designed runs so far in the game: how many, how well they went, and play fakes so far."""
    g = d.groupby(["game_id", "posteam"])
    r = ((d.play_type == "run") & (d.dropback == 0)).astype(int)
    n = r.groupby([d.game_id, d.posteam]).cumsum() - r
    s = (r * d.success.fillna(0))
    s = s.groupby([d.game_id, d.posteam]).cumsum() - s
    pa = d.is_play_action * d.pa_ok
    before = pa.groupby([d.game_id, d.posteam]).cumsum() - pa
    return pd.DataFrame({"runs_before": n, "run_success_before": np.where(n >= 5, s / n.clip(lower=1), np.nan), "pa_before": before,
                         "snap": g.cumcount()}, index=d.index)


# -------------------------------------------------------------------------------------------------------------- charts
def _forest(ax, rows, color):
    for i, (lab, v, c) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot(v[1:], [y, y], color=c, lw=2.2, solid_capstyle="round", zorder=3)
        ax.scatter([v[0]], [y], s=58, color=c, edgecolor=plot.PLATE, lw=1.4, zorder=4)
        ax.text(v[2] + 0.004, y, f"{v[0]:+.3f}", va="center", fontsize=9.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.axvline(0, color=plot.INK, lw=1)
    ax.grid(axis="y", visible=False)
    lo, hi = ax.get_xlim()
    ax.set_xlim(lo, hi + 0.06 * (hi - lo))


def chart_edges(f):
    fig, ax = plt.subplots(figsize=(9, 4.6))
    a, m, r = f["play_action"], f["motion"]["pass"], f["motion"]["run"]
    _forest(ax, [("Play action, adjusted", a["epa"], plot.ACCENT), ("Play action, raw", a["raw"], plot.SOFT),
                 ("Motion on passes, adjusted", m["epa"], plot.ACCENT2), ("Motion on passes, raw", m["raw"], plot.SOFT),
                 ("Motion on runs, adjusted", r["epa"], plot.ACCENT2), ("Motion on runs, raw", r["raw"], plot.SOFT)], None)
    ax.set_xlabel("EPA per play, with the play call minus without it (95% interval)")
    plot.finish(fig, ax, "What the fake and the motion add", f"Regular seasons {FIRST}-{f['current_season']} (through Week {f['through_week']}); gray is the raw gap, colour holds the situation fixed",
                OUT / "edges.png", SRC)


def chart_usage(f):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
    u = f["diminishing"]
    for ax, rows, xl in ((axs[0], u["by_usage"], "Team's play-action rate in its other games"), (axs[1], u["by_order"], "Play-action dropback number in the game")):
        for i, r in enumerate(rows):
            ax.plot([i, i], r["edge"][1:], color=plot.ACCENT, lw=2.2, solid_capstyle="round", zorder=3)
            ax.scatter([i], [r["edge"][0]], s=70, color=plot.ACCENT, edgecolor=plot.PLATE, lw=1.4, zorder=4)
            ax.text(i + 0.09, r["edge"][0], f"{r['edge'][0]:+.3f}", va="center", fontsize=9.5)
        ax.set_xticks(range(len(rows)))
        ax.set_xticklabels([r["label"] for r in rows])
        ax.set_xlim(-0.5, len(rows) - 0.3)
        ax.axhline(0, color=plot.INK, lw=1)
        ax.grid(axis="x", visible=False)
        ax.set_xlabel(xl)
    axs[0].set_ylabel("Adjusted play-action edge, EPA per dropback")
    plot.finish(fig, axs[0], "Does the edge shrink with use?", "Adjusted edge by how often the team fakes (left) and how many fakes the defense has seen (right)", OUT / "usage.png", SRC, panels=True)


def chart_run(f):
    fig, ax = plt.subplots(figsize=(9, 4.4))
    rows = [(r["label"], r["edge"], plot.ACCENT) for r in f["establish_run"]["by_run_epa"]]
    _forest(ax, rows, None)
    ax.set_xlabel("Adjusted play-action edge, EPA per dropback (95% interval)")
    plot.finish(fig, ax, "Play action by how well the team runs", "Teams split into fifths by EPA per designed run in their other games that season", OUT / "run_game.png", SRC)


def chart_trend(f):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.6))
    ss = f["by_season"]
    x = [r["season"] for r in ss]
    for k, c, lab in (("motion_rate", plot.ACCENT2, "Motion, all plays"), ("pa_rate", plot.ACCENT, "Play action, dropbacks")):
        y = [100 * r[k] for r in ss]
        axs[0].plot(x, y, color=c, lw=2, marker="o", ms=7, markeredgecolor=plot.PLATE)
        axs[0].text(x[-1], y[-1] + 3, lab, ha="right", fontsize=9.5)
        axs[0].text(x[0], y[0] - 5, f"{y[0]:.0f}%", ha="center", fontsize=9.5)
        axs[0].text(x[-1], y[-1] - 5, f"{y[-1]:.0f}%", ha="center", fontsize=9.5)
    axs[0].set_ylim(0, 72)
    axs[0].set_ylabel("Share of plays, %")
    for k, c, dx, lab in (("motion_edge", plot.ACCENT2, 0.1, "Motion on passes"), ("pa_edge", plot.ACCENT, -0.1, "Play action")):
        for r in ss:
            axs[1].plot([r["season"] + dx] * 2, r[k][1:], color=c, lw=2, zorder=3)
        axs[1].scatter([v + dx for v in x], [r[k][0] for r in ss], color=c, s=50, edgecolor=plot.PLATE, zorder=4, label=lab)
    axs[1].axhline(0, color=plot.INK, lw=1)
    axs[1].set_ylabel("Adjusted edge, EPA per dropback")
    axs[1].legend(loc="upper right", fontsize=9, ncols=2)
    lo, hi = axs[1].get_ylim()
    axs[1].set_ylim(lo, hi + 0.06)
    for a in axs:
        a.set_xticks(x)
        a.grid(axis="x", visible=False)
    plot.finish(fig, axs[0], "More motion, and what it pays" if f["by_season"][-1]["motion_rate"] > f["by_season"][0]["motion_rate"] else "How often, and what it pays", "How often teams use each (left) and what it added that season (right)", OUT / "trend.png", SRC, panels=True)


# ---------------------------------------------------------------------------------------------------------------- main
def quantile_rows(d, flag, mod, q, X, fmt):
    edges = np.unique(np.quantile(d[mod].dropna(), np.linspace(0, 1, q + 1)))
    lab = pd.cut(d[mod], edges, labels=False, include_lowest=True)
    rows = edge_by_bin(d, flag, lab.map(lambda v: f"{int(v)}" if pd.notna(v) else None), X)
    for i, r in enumerate(rows):
        r["label"] = fmt(edges[i], edges[i + 1], i, len(rows))
        r["lo"], r["hi"] = round(float(edges[i]), 4), round(float(edges[i + 1]), 4)
    return rows


def main():
    from projects.in_season_snippets import completed_weeks
    OUT.mkdir(parents=True, exist_ok=True)
    cur = data.latest_season_available()
    seasons = range(FIRST, cur + 1)
    pbp = data.load_pbp(seasons, columns=PBP)
    weeks = completed_weeks(pbp[(pbp.season == cur) & (pbp.season_type == "REG")])
    ftn = load_ftn(seasons)
    # charting can lag the play-by-play in season: keep only weeks it covers, so an uncharted play is never read as "no fake"
    now = pbp[(pbp.season == cur) & pbp.week.isin(weeks) & pbp.play_type.isin(["run", "pass"])]
    got = now.game_id.isin(ftn.nflverse_game_id).groupby(now.week).mean()
    weeks = [w for w in weeks if got[w] == 1]
    pbp = pbp[(pbp.season < cur) | pbp.week.isin(weeks)]
    d = build(pbp, ftn, load_personnel(seasons))
    d = d.join(run_state(d))
    d["run"] = ((d.play_type == "run") & (d.dropback == 0)).astype(int)
    cov = d.groupby("season").charted.mean()
    if cov.min() < 0.97:
        raise SystemExit(f"FTN charting covers only {cov.min():.1%} of plays in {cov.idxmin()}")
    pa = d[d.pa_ok].copy()
    runs = d[d.ok & (d.run == 1)].copy()
    passes = d[d.ok & (d.dropback == 1)].copy()
    every = d[d.ok].copy()
    usage = other_games(pa, "is_play_action")
    mrate = other_games(every, "is_motion")
    runepa = other_games(runs, "epa")
    runsucc = other_games(runs, "success")
    rrate = other_games(every.assign(r=every.run), "r")
    for t in (pa, passes, runs):
        t[["pa_usage", "motion_usage", "run_epa", "run_succ", "run_rate"]] = pd.concat(
            [v.reindex(pd.MultiIndex.from_frame(t[["team_season", "game_id"]])).reset_index(drop=True) for v in (usage, mrate, runepa, runsucc, rrate)], axis=1).to_numpy()
    Xpa, Xp, Xr = controls(pa), controls(passes), controls(runs)

    def raw(t, flag):
        b, V, G = ols((t.epa - t.epa.mean()).to_numpy(), (t[flag] - t[flag].mean()).to_numpy(float), t.game_id)
        return iv(b[0], np.sqrt(V[0, 0]), G)

    A = pa.is_play_action == 1
    play_action = {"n": int(len(pa)), "pa": int(A.sum()), "rate": round(float(A.mean()), 4), "raw": raw(pa, "is_play_action"),
                   "epa_with": round(float(pa.epa[A].mean()), 4), "epa_without": round(float(pa.epa[~A].mean()), 4),
                   "epa": edge(pa, "is_play_action", X=Xpa)}
    thr = pa[(pa.pass_attempt == 1) & (pa.sack == 0) & pa.air_yards.notna()]
    play_action["outcomes"] = {
        "success": edge(pa, "is_play_action", "success", X=Xpa, scale=100), "yards": edge(pa, "is_play_action", "yards_gained", X=Xpa),
        "explosive": edge(pa, "is_play_action", "explosive", X=Xpa, scale=100), "sack": edge(pa, "is_play_action", "sack", X=Xpa, scale=100),
        "interception": edge(pa, "is_play_action", "interception", X=Xpa, scale=100), "air_yards": edge(thr, "is_play_action", "air_yards")}
    loc = pa.qb_location.map({"U": "under center", "S": "shotgun or pistol", "P": "shotgun or pistol"})
    play_action["by_qb_location"] = edge_by_bin(pa, "is_play_action", loc, Xpa)
    under = (pa.qb_location == "U").to_numpy(float)
    play_action["with_alignment_control"] = edge(pa, "is_play_action", X=np.column_stack([Xpa, under]))
    sit = pd.Series(np.select([(pa.down == 1), (pa.down == 2) & (pa.ydstogo <= 6), (pa.down == 2), (pa.down >= 3) & (pa.ydstogo <= 3), pa.down >= 3],
                              ["1st down", "2nd and 1-6", "2nd and 7+", "3rd/4th and 1-3", "3rd/4th and 4+"], "x"), index=pa.index)
    play_action["by_situation"] = edge_by_bin(pa, "is_play_action", sit, Xpa)
    play_action["by_motion"] = edge_by_bin(pa, "is_play_action", pa.is_motion.map({1: "motion", 0: "no motion"}), Xpa)

    motion = {}
    for k, t, X in (("pass", passes, Xp), ("run", runs, Xr)):
        who = "qb_season" if k == "pass" else "team_season"
        motion[k] = {"n": int(len(t)), "motion": int(t.is_motion.sum()), "rate": round(float(t.is_motion.mean()), 4), "raw": raw(t, "is_motion"),
                     "epa": edge(t, "is_motion", who=who, X=X), "success": edge(t, "is_motion", "success", who=who, X=X, scale=100)}
    motion["pass"]["no_play_action"] = edge(passes[passes.is_play_action == 0], "is_motion")
    motion["pass"]["play_action_held_fixed"] = edge(passes, "is_motion", X=np.column_stack([Xp, passes.is_play_action]))

    # robustness: every version is the play-action edge in EPA, then motion on passes
    def rob(t, flag, name, **k):
        return {"version": name, "edge": edge(t, flag, **k), "n": int(len(t))}
    allpa = passes.copy()
    close = lambda t: t[t.wp.between(0.1, 0.9) & (t.half_seconds_remaining > 120)]  # noqa: E731
    robustness = {"play_action": [
        {"version": "main", "edge": play_action["epa"], "n": play_action["n"]},
        rob(allpa, "is_play_action", "run-pass options and screens put back"), rob(pa[pa.qb_scramble == 0], "is_play_action", "scrambles out"),
        rob(pa[pa.season > 2022], "is_play_action", "2022 out"), rob(close(pa), "is_play_action", "win probability 10-90%, last two minutes of halves out"),
        rob(pa[pa.down <= 2], "is_play_action", "1st and 2nd down only"), rob(pa[pa.season < cur], "is_play_action", "seasons with personnel data only"),
        {"version": "personnel not held fixed", "edge": edge(pa, "is_play_action", X=controls(pa, personnel=False)), "n": play_action["n"]},
        {"version": "quarterback alignment held fixed", "edge": play_action["with_alignment_control"], "n": play_action["n"]}],
        "motion_pass": [{"version": "main", "edge": motion["pass"]["epa"], "n": motion["pass"]["n"]},
                        rob(pa, "is_motion", "screens and run-pass options out"), rob(passes[passes.season > 2022], "is_motion", "2022 out"),
                        rob(close(passes), "is_motion", "win probability 10-90%, last two minutes of halves out"),
                        {"version": "play action held fixed", "edge": motion["pass"]["play_action_held_fixed"], "n": motion["pass"]["n"]}]}

    # 2. diminishing returns
    pct = lambda lo, hi, i, n: f"{100 * lo:.0f}-{100 * hi:.0f}%"  # noqa: E731
    order = pd.Series(None, index=pa.index, dtype=object)
    for i, (lo, hi, _) in enumerate(GAME_BINS):
        order[pa.pa_before.between(lo, hi)] = str(i)
    by_order = edge_by_bin(pa, "is_play_action", order, np.column_stack([Xpa, pa.snap]))
    for r, (_, _, lab) in zip(by_order, GAME_BINS):
        r["label"] = lab
    dim = {"usage": interaction(pa, "is_play_action", "pa_usage", 0.10, X=Xpa), "by_usage": quantile_rows(pa, "is_play_action", "pa_usage", 4, Xpa, pct),
           "order": interaction(pa, "is_play_action", "pa_before", 1, cl="game_id", X=np.column_stack([Xpa, pa.snap])), "by_order": by_order,
           "motion_usage": interaction(passes, "is_motion", "motion_usage", 0.10, X=Xp), "by_motion_usage": quantile_rows(passes, "is_motion", "motion_usage", 4, Xp, pct)}

    te = team_edges(pa, "is_play_action", Xpa)
    tm = team_edges(passes, "is_motion", Xp)
    off = every.groupby(["season", "posteam"]).agg(off_epa=("epa", "mean"), motion_rate=("is_motion", "mean")).reset_index()
    te = te.merge(off, on=["season", "posteam"]).merge(pa.groupby(["season", "posteam"]).epa.mean().rename("dropback_epa").reset_index(), on=["season", "posteam"])
    te = te.merge(runs.groupby(["season", "posteam"]).epa.mean().rename("run_epa").reset_index(), on=["season", "posteam"])
    pr = next_season(te, ["rate", "edge", "off_epa", "motion_rate", "dropback_epa"])

    def change(x, y):
        dx, dy = pr[x + "_next"] - pr[x], pr[y + "_next"] - pr[y]
        b, V, G = ols((dy - dy.mean()).to_numpy(), (dx - dx.mean()).to_numpy() / 0.10, pr.posteam)
        return {"slope_per_10pts": iv(b[0], np.sqrt(V[0, 0]), G), "r": boot_cor(dx, dy, pr.posteam), "pairs": int(len(pr))}
    dim["changes"] = {"pa_rate_vs_dropback_epa": change("rate", "dropback_epa"), "motion_rate_vs_offense_epa": change("motion_rate", "off_epa")}
    repeat = {"rate_yoy": boot_cor(pr.rate, pr.rate_next, pr.posteam), "edge_yoy": boot_cor(pr.edge, pr.edge_next, pr.posteam),
              "edge_split_half": boot_cor(te.edge_odd, te.edge_even, te.posteam), "pairs": int(len(pr)), "team_seasons": int(len(te)),
              "edge_sd": round(float(te.edge.std()), 3), "typical_se": round(float(te.se.median()), 3), "true_sd": round(true_sd(te.edge, te.se), 3),
              "motion_rate_yoy": boot_cor(pr.motion_rate, pr.motion_rate_next, pr.posteam), "motion_edge_split_half": boot_cor(tm.edge_odd, tm.edge_even, tm.posteam),
              "motion_true_sd": round(true_sd(tm.edge, tm.se), 3)}

    # 3. does play action need the run?
    fifth = ["Worst fifth of run games", "Second fifth", "Middle fifth", "Fourth fifth", "Best fifth of run games"]
    run = {"run_epa": interaction(pa, "is_play_action", "run_epa", 0.05, X=Xpa), "run_success": interaction(pa, "is_play_action", "run_succ", 0.05, X=Xpa),
           "run_rate": interaction(pa, "is_play_action", "run_rate", 0.05, X=Xpa),
           "success_so_far": interaction(pa, "is_play_action", "run_success_before", 0.10, cl="game_id", X=Xpa),
           "runs_so_far": interaction(pa, "is_play_action", "runs_before", 5, cl="game_id", X=np.column_stack([Xpa, pa.snap])),
           "by_run_epa": quantile_rows(pa, "is_play_action", "run_epa", 5, Xpa, lambda lo, hi, i, n: fifth[i])}

    by_season = []
    for s in seasons:
        k, kp = pa.season == s, passes.season == s
        by_season.append({"season": int(s), "pa_rate": round(float(pa.is_play_action[k].mean()), 4), "pa_edge": edge(pa[k], "is_play_action"),
                          "motion_rate": round(float(every.is_motion[every.season == s].mean()), 4), "motion_edge": edge(passes[kp], "is_motion"),
                          "pass_motion_rate": round(float(passes.is_motion[kp].mean()), 4)})
    trend = {"play_action": interaction(pa, "is_play_action", "season", 1, cl="game_id", X=Xpa), "motion_pass": interaction(passes, "is_motion", "season", 1, cl="game_id", X=Xp),
             "play_action_2022_out": interaction(pa[pa.season > 2022], "is_play_action", "season", 1, cl="game_id")}
    games = pa.groupby(["game_id", "posteam"]).ngroups
    per_game = len(pa) / games
    value = {"dropbacks_per_game": round(per_game, 1),
             "points_per_season_per_10pts": [round(17 * per_game * 0.10 * v, 1) for v in play_action["epa"]]}
    board = te[te.season == cur].sort_values("rate", ascending=False)
    nm = lambda r: [r.posteam, round(float(r["rate"]), 3)]  # noqa: E731
    mb = te[te.season == cur].sort_values("motion_rate", ascending=False)
    pulled = {p: dt.datetime.fromtimestamp((data.DATA_DIR / p).stat().st_mtime, dt.timezone.utc).date().isoformat()
              for p in (f"pbp_{cur}.parquet", f"ftn_charting_{cur}.parquet", f"participation_{cur - 1}.parquet")}
    f = {"seasons": f"{FIRST}-{cur}", "current_season": int(cur), "through_week": int(max(weeks)), "plays": int(len(d)), "charted": round(float(d.charted.mean()), 4),
         "dropped": {"scrambles_2022": int(((d.season == 2022) & (d.qb_scramble == 1)).sum()), "trick": int(d.is_trick_play.sum()),
                     "rpo_dropbacks": int((d.ok & (d.dropback == 1) & (d.is_rpo == 1)).sum()),
                     "screens": int((d.ok & (d.dropback == 1) & (d.is_rpo == 0) & (d.is_screen_pass == 1)).sum())},
         "scramble_pa_2022": round(float(d[(d.season == 2022) & (d.qb_scramble == 1)].is_play_action.mean()), 3),
         "scramble_pa_later": round(float(d[(d.season > 2022) & (d.qb_scramble == 1)].is_play_action.mean()), 3),
         "personnel_through": int(d[d.pers != "unknown"].season.max()), "pulled": pulled, "play_action": play_action, "motion": motion,
         "robustness": robustness, "diminishing": dim, "repeat": repeat, "establish_run": run, "by_season": by_season, "trend": trend,
         "held_out": {"train": f"{FIRST}-{TRAIN_LAST}", "test": f"{TRAIN_LAST + 1}-{cur}", "play_action": held_out(pa, "is_play_action", "qb_season", Xpa),
                      "motion_pass": held_out(passes, "is_motion", "qb_season", Xp)},
         "value": value, "board": {"pa_most": [nm(r) for _, r in board.head(3).iterrows()], "pa_least": [nm(r) for _, r in board.tail(3).iloc[::-1].iterrows()],
                                   "motion_most": [[r.posteam, round(float(r.motion_rate), 3)] for _, r in mb.head(3).iterrows()],
                                   "motion_least": [[r.posteam, round(float(r.motion_rate), 3)] for _, r in mb.tail(3).iloc[::-1].iterrows()]}}
    (OUT / "findings.json").write_text(json.dumps(f, indent=1))
    te.round(4).rename(columns={"posteam": "team", "plays": "dropbacks", "used": "play_action", "rate": "pa_rate", "edge": "pa_edge", "se": "pa_edge_se"}).to_csv(OUT / "team_seasons.csv", index=False)
    pd.DataFrame([{"call": k, "version": r["version"], "edge": r["edge"][0], "lo": r["edge"][1], "hi": r["edge"][2], "plays": r["n"]}
                  for k, v in robustness.items() for r in v]).to_csv(OUT / "robustness.csv", index=False)
    plot.style()
    chart_edges(f); chart_usage(f); chart_run(f); chart_trend(f)
    return f


if __name__ == "__main__":
    main()
