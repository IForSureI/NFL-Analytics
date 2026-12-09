"""15 Third downs and the red zone: skill or luck?

The question: a team that converts more third downs, or scores touchdowns on more of its red-zone trips, than its
situations predict looks efficient. Is that a trait it will keep, or a run of bounces that will fade? My prior,
stated before the results: mostly luck. My 2026 weekly database found third downs over expected repeat weakly
between halves of a season (r about 0.33, 2022-25) and red-zone TD rate barely (about 0.06); I re-derive both here
from scratch on twenty seasons.

  (a) A third-down conversion model from yards to go, field position, score, quarter, the clock and the offense's
      early-down pass rate so far that season; fit on 2018-2023, tested on 2024-2025 against a yards-to-go-only
      model and the league rate (Brier score, log loss, calibration by decile).
  (b) A red-zone touchdown model from each trip's start yard line (the first snap at the opponent's 20 or closer),
      fit and tested the same way.
  (c) Team third downs over expected and red-zone TD rate over expected, offense and defense, 2006-2025.
  (d) Repeatability: split-half within a season (random game splits and odd vs even weeks) and year to year, with
      intervals that resample whole franchises; the regression constant k that follows.
  (e) Regression toward the mean by empirical Bayes: k fit on 2006-2017 and tested on 2018-2025 by forecasting
      games 9 on from games 1-8.
  (f) Does first-half overperformance predict second-half offense EPA or wins? Fit on 2006-2017, tested on 2018-2025.
  (g) 2026 through the latest completed week: every team's observed and regressed rates, with intervals, and the
      teams whose third-down and red-zone results are most likely to fall back.

Data: nflverse play-by-play 2006-2026, regular season (nflfastR EPA and drive fields).
Run: python -m projects.third_down_luck
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm

from nflan import data, plot

OUT = Path("reports/15-third-down-luck")
SRC = "Data: nflverse play-by-play (nflfastR), regular seasons. Chart: Dylan Fanelli"
FIRST = 2006
MODEL_TRAIN, MODEL_TEST = (2018, 2023), (2024, 2025)
EB_TRAIN_LAST = 2017                      # k fit on 2006-2017, tested on 2018-2025
EARLY_GAMES = 8                           # first half of a season = a team's first 8 games
N_SPLITS, N_BOOT_SPLITS, B_SPLIT, B_R = 100, 20, 500, 1000
SEASON_GAMES = 17

COLS = ["season", "season_type", "week", "game_id", "play_id", "posteam", "defteam", "home_team", "away_team",
        "home_score", "away_score", "play_type", "down", "ydstogo", "yardline_100", "goal_to_go", "qtr",
        "half_seconds_remaining", "score_differential", "epa", "first_down", "third_down_converted", "td_team",
        "two_point_attempt", "fixed_drive", "fixed_drive_result", "posteam_score", "posteam_score_post", "qb_dropback"]


# =====================================================================================================
# Engine (pure functions; tested on made-up data in tests/test_third_down_luck.py)
# =====================================================================================================
def k_from_r(r: float, n_half: float) -> float:
    """Regression constant from a split-half r on halves of n_half trials: r = n/(n+k), so k = n(1-r)/r."""
    if not np.isfinite(r) or r <= 0:
        return float("inf")
    return float(n_half * (1 - r) / r)


def reliability(n, k):
    """Share of an observed difference from the league that is signal after n trials: n / (n + k)."""
    n = np.asarray(n, float)
    if not np.isfinite(k):
        return np.zeros_like(n) if n.ndim else 0.0
    out = n / (n + k)
    return out if n.ndim else float(out)


def eb_posterior(obs, n, k, tau2):
    """Normal-normal empirical Bayes around a league mean of zero: the regressed estimate rel * obs and its standard
    deviation sqrt(tau2 * (1 - rel)), where tau2 is the spread of true team levels and rel = n / (n + k)."""
    rel = reliability(n, k)
    return rel * np.asarray(obs, float), np.sqrt(tau2 * (1 - rel))


def brier(y, p) -> float:
    return float(np.mean((np.asarray(y, float) - np.asarray(p, float)) ** 2))


def log_loss(y, p) -> float:
    y = np.asarray(y, float); p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def calibration_table(y, p, bins: int = 10) -> pd.DataFrame:
    """Predicted against observed by decile of the prediction."""
    d = pd.DataFrame({"y": np.asarray(y, float), "p": np.asarray(p, float)})
    d["bin"] = pd.qcut(d.p.rank(method="first"), bins, labels=False)
    g = d.groupby("bin").agg(pred=("p", "mean"), obs=("y", "mean"), n=("y", "size")).reset_index()
    return g


def calibration_slope(y, p) -> tuple[float, float]:
    """Intercept and slope of a logistic fit of the outcome on the logit of the prediction; (0, 1) is perfect."""
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    X = sm.add_constant(np.log(p / (1 - p)))
    m = sm.Logit(np.asarray(y, float), X).fit(disp=0)
    return float(m.params[0]), float(m.params[1])


def center(v: np.ndarray, season: np.ndarray) -> np.ndarray:
    """Subtract each season's mean across teams, so a league-wide drift is not counted as a team trait."""
    v = np.asarray(v, float)
    return v - pd.Series(v).groupby(np.asarray(season)).transform("mean").to_numpy()


def unit_values(key: np.ndarray, num: np.ndarray, den: np.ndarray, mask: np.ndarray, n_units: int):
    """Per-unit sum(num)/sum(den) over the rows in mask; NaN where the unit has no trials."""
    s_num = np.bincount(key[mask], num[mask], minlength=n_units)
    s_den = np.bincount(key[mask], den[mask], minlength=n_units)
    with np.errstate(invalid="ignore", divide="ignore"):
        return s_num / s_den, s_den


def random_split(key: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A boolean mask that puts floor(n/2) of each unit's games in half A, chosen at random; games stay whole."""
    order = rng.permutation(len(key))
    k = key[order]
    srt = np.argsort(k, kind="stable")
    ks = k[srt]
    start = np.r_[0, np.flatnonzero(np.diff(ks)) + 1]
    rank = np.arange(len(ks)) - np.repeat(start, np.diff(np.r_[start, len(ks)]))
    size = np.bincount(ks)
    in_a = rank < size[ks] // 2
    mask = np.zeros(len(key), bool)
    mask[order[srt]] = in_a
    return mask


def _r_centered(a, b, season, units):
    m = np.isfinite(a) & np.isfinite(b) & np.isin(np.arange(len(a)), units)
    if m.sum() < 5:
        return float("nan")
    ac = a.copy(); bc = b.copy()
    ac[m] = center(a[m], season[m]); bc[m] = center(b[m], season[m])
    return float(np.corrcoef(ac[m], bc[m])[0, 1])


def _boot_units(cluster: np.ndarray, rng: np.random.Generator, b: int):
    """Draws of unit indices that resample whole clusters (franchises)."""
    groups = pd.Series(np.arange(len(cluster))).groupby(cluster).apply(lambda s: s.to_numpy())
    mem = list(groups.values)
    for _ in range(b):
        yield np.concatenate([mem[j] for j in rng.integers(0, len(mem), len(mem))])


def split_half(key, num, den, season_u, cluster_u, rng, n_splits=N_SPLITS, n_boot_splits=N_BOOT_SPLITS, b=B_SPLIT,
               masks=None):
    """Mean split-half r over random game splits (seasons centred), with a 95% interval that resamples franchises
    over a subset of the splits. Also returns the mean half sample and the true-level variance tau2 = r * var(half)."""
    n_units = len(season_u)
    masks = masks if masks is not None else [random_split(key, rng) for _ in range(n_splits)]
    halves = []
    for m in masks:
        a, da = unit_values(key, num, den, m, n_units)
        bb, db = unit_values(key, num, den, ~m, n_units)
        halves.append((a, bb, da, db))
    allu = np.arange(n_units)
    rs = [_r_centered(a, bb, season_u, allu) for a, bb, _, _ in halves]
    r = float(np.nanmean(rs))
    n_half = float(np.mean([np.nanmean(np.r_[da, db]) for _, _, da, db in halves]))
    var_half = float(np.mean([np.nanvar(np.r_[center(a, season_u), center(bb, season_u)]) for a, bb, _, _ in halves]))
    boots = []
    sub = halves[:n_boot_splits]
    for idx in _boot_units(cluster_u, rng, b):
        vals = []
        for a, bb, _, _ in sub:
            aa, bbb, ss = a[idx], bb[idx], season_u[idx]
            ok = np.isfinite(aa) & np.isfinite(bbb)
            if ok.sum() < 5:
                continue
            vals.append(np.corrcoef(center(aa[ok], ss[ok]), center(bbb[ok], ss[ok]))[0, 1])
        boots.append(np.nanmean(vals))
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    return {"r": r, "ci": [float(lo), float(hi)], "n_half": n_half, "tau2": max(r, 0.0) * var_half, "units": int(n_units)}


def year_to_year(val: pd.DataFrame, col: str, rng, b=B_R) -> dict:
    """A team's full season against its next season, seasons centred; interval resamples franchises."""
    v = val[["season", "team", col]].dropna().copy()
    v[col] = center(v[col].to_numpy(), v.season.to_numpy())
    nxt = v.assign(season=v.season - 1).rename(columns={col: "next"})
    j = v.merge(nxt, on=["season", "team"]).reset_index(drop=True)
    x, y = j[col].to_numpy(), j["next"].to_numpy()
    r = float(np.corrcoef(x, y)[0, 1])
    bs = [np.corrcoef(x[i], y[i])[0, 1] for i in _boot_units(j.team.to_numpy(), rng, b)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"r": r, "ci": [float(lo), float(hi)], "pairs": int(len(j))}


def ols(y, X):
    X = np.column_stack([np.ones(len(y)), np.asarray(X, float).reshape(len(y), -1)])
    return np.linalg.lstsq(X, np.asarray(y, float), rcond=None)[0]


def oos_r2(x_tr, y_tr, x_te, y_te) -> float:
    """Out-of-sample R^2 of an OLS fit on train, scored on test against the train mean."""
    beta = ols(y_tr, x_tr)
    Xt = np.column_stack([np.ones(len(y_te)), np.asarray(x_te, float).reshape(len(y_te), -1)])
    sse = np.sum((np.asarray(y_te) - Xt @ beta) ** 2)
    sst = np.sum((np.asarray(y_te) - np.mean(y_tr)) ** 2)
    return float(1 - sse / sst)


def boot_coef(y, X, cluster, rng, b=B_R) -> list[list[float]]:
    """OLS coefficients (intercept first) with 95% intervals resampling whole clusters."""
    y = np.asarray(y, float); X = np.asarray(X, float).reshape(len(y), -1)
    est = ols(y, X)
    bs = np.array([ols(y[i], X[i]) for i in _boot_units(np.asarray(cluster), rng, b)])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    return [[float(e), float(l), float(h)] for e, l, h in zip(est, lo, hi)]


# =====================================================================================================
# Models
# =====================================================================================================
def third_features(t: pd.DataFrame, full: bool = True) -> np.ndarray:
    """Design matrix for the third-down model. full=False is the yards-to-go-only baseline."""
    y = t.ydstogo.clip(1, 25).to_numpy(float)
    cols = [np.ones(len(t)), np.log(y), (y == 1).astype(float), (y == 2).astype(float), np.maximum(y - 10, 0) / 10,
            (y >= 15).astype(float)]
    if full:
        yl = t.yardline_100.to_numpy(float)
        sd = t.score_differential.clip(-24, 24).to_numpy(float) / 7
        q = t.qtr.clip(1, 4).to_numpy()
        late = (q == 4).astype(float)
        cols += [t.goal_to_go.fillna(0).to_numpy(float), yl / 100, (yl <= 5).astype(float), (yl >= 90).astype(float),
                 sd, np.abs(sd), late, late * sd, (q == 2).astype(float), (q == 3).astype(float),
                 (t.half_seconds_remaining.to_numpy(float) <= 120).astype(float),
                 t.pass_rate.to_numpy(float) - 0.55]
    return np.column_stack(cols)


THIRD_NAMES = ["const", "log yards to go", "3rd-and-1", "3rd-and-2", "yards to go beyond 10 / 10", "3rd-and-15 or longer", "goal to go", "yards from end zone / 100",
               "inside the 5", "backed up (own 10 or worse)", "score margin / 7", "|score margin| / 7", "4th quarter or OT",
               "4th quarter x margin", "2nd quarter", "3rd quarter", "last 2 minutes of a half", "offense pass rate (centred)"]


def rz_features(start: pd.Series) -> np.ndarray:
    yl = start.clip(1, 20).to_numpy(float)
    return np.column_stack([np.ones(len(yl)), np.log(yl), yl / 20])


def trait_label(rel_17: float, split_lo: float, yoy_lo: float) -> str:
    """How much of a full 17-game season's number is a team trait, in words. A number whose split-half or year-to-year
    interval reaches zero is not called a skill at all."""
    if split_lo <= 0 or yoy_lo <= 0:
        return "no measurable skill"
    if rel_17 >= 0.6:
        return "mostly skill"
    if rel_17 >= 0.4:
        return "about half skill"
    if rel_17 >= 0.2:
        return "mostly luck"
    return "almost all luck"


def fit_logit(y, X):
    return sm.Logit(np.asarray(y, float), X).fit(disp=0)


# =====================================================================================================
# Data
# =====================================================================================================
def scrimmage(p: pd.DataFrame) -> pd.DataFrame:
    return p[p.play_type.isin(["pass", "run"]) & p.epa.notna() & p.down.notna() & (p.two_point_attempt != 1)].copy()


def team_games(p: pd.DataFrame) -> pd.DataFrame:
    """One row per team per game with its game number, result and season-to-date early-down pass rate (before it)."""
    g = p.drop_duplicates("game_id")[["season", "week", "game_id", "home_team", "away_team", "home_score", "away_score"]]
    side = pd.concat([g.assign(team=g.home_team, pf=g.home_score, pa=g.away_score),
                      g.assign(team=g.away_team, pf=g.away_score, pa=g.home_score)])
    side["win"] = np.where(side.pf > side.pa, 1.0, np.where(side.pf == side.pa, 0.5, 0.0))
    side = side.sort_values(["season", "team", "week"])
    side["game_no"] = side.groupby(["season", "team"]).cumcount() + 1
    return side[["season", "week", "game_id", "team", "pf", "pa", "win", "game_no"]].reset_index(drop=True)


def add_pass_rate(sc: pd.DataFrame, tg: pd.DataFrame) -> pd.DataFrame:
    """The offense's early-down (1st and 2nd down) dropback rate over its earlier games that season; the league rate
    of the training seasons in its first game. Known before the snap, so the model never sees the play's own result."""
    e = sc[sc.down.isin([1, 2])].groupby(["game_id", "posteam"]).agg(db=("qb_dropback", "sum"), n=("qb_dropback", "size"))
    e = e.reset_index().rename(columns={"posteam": "team"})
    t = tg.merge(e, on=["game_id", "team"], how="left").fillna({"db": 0, "n": 0}).sort_values(["season", "team", "game_no"])
    grp = t.groupby(["season", "team"])
    cdb = grp.db.cumsum() - t.db
    cn = grp.n.cumsum() - t.n
    t["pass_rate"] = np.where(cn > 0, cdb / cn.where(cn > 0, 1), np.nan)
    return t[["game_id", "team", "pass_rate"]].rename(columns={"team": "posteam"})


def third_downs(sc: pd.DataFrame) -> pd.DataFrame:
    t = sc[sc.down == 3].copy()
    t["conv"] = ((t.third_down_converted == 1) | (t.first_down == 1) | (t.td_team == t.posteam)).astype(int)
    return t


def rz_trips(p: pd.DataFrame, sc: pd.DataFrame) -> pd.DataFrame:
    """One row per drive with a scrimmage snap at the opponent's 20 or closer: the start yard line of the trip (its
    first such snap), whether the drive ended in a touchdown, and the points the offense scored on the drive."""
    rz = sc[sc.yardline_100 <= 20].sort_values(["game_id", "play_id"])
    d = rz.groupby(["season", "week", "game_id", "posteam", "defteam", "fixed_drive"]).agg(
        start=("yardline_100", "first"), result=("fixed_drive_result", "first")).reset_index()
    d["td"] = (d.result == "Touchdown").astype(int)
    own = p[p.posteam.notna() & p.fixed_drive.notna()]
    pts = own.groupby(["game_id", "fixed_drive", "posteam"]).agg(lo=("posteam_score", "min"), hi=("posteam_score_post", "max"))
    pts = (pts.hi - pts.lo).rename("points").reset_index()
    d = d.merge(pts, on=["game_id", "fixed_drive", "posteam"], how="left")
    d["points"] = d.points.fillna(0).clip(lower=0)
    return d


def pull_info(paths) -> dict:
    return {p.name: dt.date.fromtimestamp(p.stat().st_mtime).isoformat() for p in paths if p.exists()}


def r3(x, d=4):
    return None if x is None or not np.isfinite(x) else round(float(x), d)


def rl(xs, d=4):
    return [r3(x, d) for x in xs]


# =====================================================================================================
# Main
# =====================================================================================================
def main():
    plot.style(); OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(15)
    cur = data.latest_season_available()
    p = data.load_pbp(range(FIRST, cur + 1), columns=COLS)
    p = p[p.season_type == "REG"].copy()
    through_week = int(p[p.season == cur].week.max())
    last = cur - 1
    find = {"pulled": pull_info([data.DATA_DIR / f"pbp_{cur}.parquet"]), "seasons": f"{FIRST}-{last}",
            "current_season": cur, "through_week": through_week,
            "model_train": f"{MODEL_TRAIN[0]}-{MODEL_TRAIN[1]}", "model_test": f"{MODEL_TEST[0]}-{MODEL_TEST[1]}",
            "eb_train": f"{FIRST}-{EB_TRAIN_LAST}", "eb_test": f"{EB_TRAIN_LAST + 1}-{last}",
            "n_splits": N_SPLITS, "boot_split": B_SPLIT, "boot_r": B_R, "early_games": EARLY_GAMES,
            "prior": "mostly luck: both repeat weakly, regress hard and fade in the second half of a season"}

    sc = scrimmage(p)
    tg = team_games(p)
    pr = add_pass_rate(sc, tg)
    t3 = third_downs(sc).merge(pr, on=["game_id", "posteam"], how="left")
    train_pass_rate = float(t3[t3.season.between(*MODEL_TRAIN)].pass_rate.mean())
    t3["pass_rate"] = t3.pass_rate.fillna(train_pass_rate)
    find["third_downs_all"] = int((t3.season <= last).sum())

    # ---------------- (a) third-down model ----------------
    tr = t3[t3.season.between(*MODEL_TRAIN)]
    te = t3[t3.season.between(*MODEL_TEST)]
    m_full = fit_logit(tr.conv, third_features(tr))
    m_ytg = fit_logit(tr.conv, third_features(tr, full=False))
    p_full = m_full.predict(third_features(te)); p_ytg = m_ytg.predict(third_features(te, full=False))
    p_const = np.full(len(te), tr.conv.mean())
    y = te.conv.to_numpy()
    gid = te.game_id.to_numpy()
    # paired bootstrap of the Brier gap by game
    games_u, inv = np.unique(gid, return_inverse=True)
    e_full, e_ytg, e_c = (y - p_full) ** 2, (y - p_ytg) ** 2, (y - p_const) ** 2
    sf, sy, scn = (np.bincount(inv, e) for e in (e_full, e_ytg, e_c))
    cnt = np.bincount(inv)
    bs_y, bs_c = [], []
    for _ in range(B_R):
        i = rng.integers(0, len(games_u), len(games_u))
        n = cnt[i].sum()
        bs_y.append((sf[i].sum() - sy[i].sum()) / n); bs_c.append((sf[i].sum() - scn[i].sum()) / n)
    b_full, b_ytg, b_c = brier(y, p_full), brier(y, p_ytg), brier(y, p_const)
    ci_, cs_ = calibration_slope(y, p_full)
    cal = calibration_table(y, p_full)
    cal_y = calibration_table(y, p_ytg)
    find["third_model"] = {
        "train_n": int(len(tr)), "test_n": int(len(te)), "test_rate": r3(y.mean()),
        "brier_full": r3(b_full, 5), "brier_ytg": r3(b_ytg, 5), "brier_const": r3(b_c, 5),
        "brier_skill_vs_const": r3(1 - b_full / b_c), "brier_skill_ytg_vs_const": r3(1 - b_ytg / b_c),
        "brier_full_minus_ytg": rl([b_full - b_ytg, *np.percentile(bs_y, [2.5, 97.5])], 5),
        "brier_full_minus_const": rl([b_full - b_c, *np.percentile(bs_c, [2.5, 97.5])], 5),
        "logloss_full": r3(log_loss(y, p_full)), "logloss_ytg": r3(log_loss(y, p_ytg)), "logloss_const": r3(log_loss(y, p_const)),
        "cal_intercept": r3(ci_, 3), "cal_slope": r3(cs_, 3),
        "cal_max_abs_gap": r3(float((cal.obs - cal.pred).abs().max()), 4),
        "cal_max_abs_gap_ytg": r3(float((cal_y.obs - cal_y.pred).abs().max()), 4),
        "coef": {n: r3(c, 4) for n, c in zip(THIRD_NAMES, m_full.params)},
        "train_pass_rate": r3(train_pass_rate, 3)}
    ex = pd.DataFrame({"ydstogo": [1, 3, 5, 10], "yardline_100": 60, "goal_to_go": 0, "score_differential": 0, "qtr": 2,
                       "half_seconds_remaining": 600, "pass_rate": train_pass_rate})
    find["third_model"]["expected_neutral_by_ytg"] = {str(a): r3(b, 3) for a, b in zip(ex.ydstogo, m_full.predict(third_features(ex)))}
    pd.concat([cal.assign(model="full"), cal_y.assign(model="yards to go only")]).to_csv(OUT / "third_down_calibration.csv", index=False)
    print("third model", find["third_model"]["brier_full"], find["third_model"]["brier_ytg"], find["third_model"]["brier_const"])

    # Production expectation: refit on every completed season from 2018 (the train and test seasons together)
    prod = t3[t3.season.between(MODEL_TRAIN[0], last)]
    m_prod = fit_logit(prod.conv, third_features(prod))
    m_prod_y = fit_logit(prod.conv, third_features(prod, full=False))
    t3["x"] = m_prod.predict(third_features(t3)); t3["x_ytg"] = m_prod_y.predict(third_features(t3, full=False))
    t3["xv"] = t3.x * (1 - t3.x)

    # ---------------- (b) red-zone model ----------------
    rz = rz_trips(p, sc)
    rtr = rz[rz.season.between(*MODEL_TRAIN)]; rte = rz[rz.season.between(*MODEL_TEST)]
    m_rz = fit_logit(rtr.td, rz_features(rtr.start))
    pr_rz = m_rz.predict(rz_features(rte.start)); pc_rz = np.full(len(rte), rtr.td.mean())
    rcal = calibration_table(rte.td, pr_rz, bins=5)
    rcal.to_csv(OUT / "red_zone_calibration.csv", index=False)
    rprod = rz[rz.season.between(MODEL_TRAIN[0], last)]
    m_rz_p = fit_logit(rprod.td, rz_features(rprod.start))
    rz["x"] = m_rz_p.predict(rz_features(rz.start)); rz["xv"] = rz.x * (1 - rz.x)
    by_start = rprod.assign(x=m_rz_p.predict(rz_features(rprod.start))).groupby("start").agg(
        trips=("td", "size"), td_rate=("td", "mean"), expected=("x", "mean")).reset_index()
    by_start.to_csv(OUT / "red_zone_by_start.csv", index=False)
    rb = brier(rte.td, pr_rz); rbc = brier(rte.td, pc_rz)
    find["rz_model"] = {"train_n": int(len(rtr)), "test_n": int(len(rte)), "test_rate": r3(rte.td.mean()),
                        "brier": r3(rb, 5), "brier_const": r3(rbc, 5), "brier_skill_vs_const": r3(1 - rb / rbc),
                        "cal_max_abs_gap": r3(float((rcal.obs - rcal.pred).abs().max())),
                        "expected_at": {str(s): r3(v, 3) for s, v in zip([1, 5, 10, 15, 20], m_rz_p.predict(rz_features(pd.Series([1, 5, 10, 15, 20]))))},
                        "trips_all": int((rz.season <= last).sum()),
                        "first_snap_inside_10_share": r3(float((rprod.start <= 10).mean()), 3)}
    # what a conversion and a red-zone touchdown are worth, 2018 on
    t_rec = t3[t3.season.between(MODEL_TRAIN[0], last)]
    v3 = float(t_rec[t_rec.conv == 1].epa.mean() - t_rec[t_rec.conv == 0].epa.mean())
    vrz = float(rprod[rprod.td == 1].points.mean() - rprod[rprod.td == 0].points.mean())
    find["value_conversion_epa"] = r3(v3, 3); find["value_rz_td_points"] = r3(vrz, 3)
    find["rz_points_td_trip"] = r3(float(rprod[rprod.td == 1].points.mean()), 3)
    find["rz_points_other_trip"] = r3(float(rprod[rprod.td == 0].points.mean()), 3)

    # ---------------- (c) team-game table ----------------
    key = ["season", "game_id"]
    t3["oe"] = t3.conv - t3.x; t3["oe_ytg"] = t3.conv - t3.x_ytg
    o3 = t3.groupby(key + ["posteam"]).agg(att=("conv", "size"), conv=("conv", "sum"), x=("x", "sum"), xv=("xv", "sum"),
                                           x_ytg=("x_ytg", "sum")).reset_index().rename(columns={"posteam": "team"})
    d3 = t3.groupby(key + ["defteam"]).agg(d_att=("conv", "size"), d_conv=("conv", "sum"), d_x=("x", "sum")).reset_index().rename(columns={"defteam": "team"})
    orz = rz.groupby(key + ["posteam"]).agg(trips=("td", "size"), td=("td", "sum"), xtd=("x", "sum"), xtdv=("xv", "sum")).reset_index().rename(columns={"posteam": "team"})
    drz = rz.groupby(key + ["defteam"]).agg(d_trips=("td", "size"), d_td=("td", "sum"), d_xtd=("x", "sum")).reset_index().rename(columns={"defteam": "team"})
    sc["early"] = sc.down.isin([1, 2]).astype(int); sc["epa_early"] = sc.epa * sc.early
    oe = sc.groupby(key + ["posteam"]).agg(plays=("epa", "size"), epa=("epa", "sum"), early=("early", "sum"),
                                           epa_early=("epa_early", "sum")).reset_index().rename(columns={"posteam": "team"})
    de = sc.groupby(key + ["defteam"]).agg(d_plays=("epa", "size"), d_epa=("epa", "sum")).reset_index().rename(columns={"defteam": "team"})
    G = tg.copy()
    for x in (o3, d3, orz, drz, oe, de):
        G = G.merge(x, on=["season", "game_id", "team"], how="left")
    G = G.fillna(0)
    G["oe3"] = G.conv - G.x; G["oe3_ytg"] = G.conv - G.x_ytg; G["d_oe3"] = G.d_conv - G.d_x
    G["oerz"] = G.td - G.xtd; G["d_oerz"] = G.d_td - G.d_xtd
    G.to_csv(OUT / "team_games.csv", index=False)
    find["team_games"] = int((G.season <= last).sum())

    hist = G[G.season <= last].reset_index(drop=True)
    us = hist[["season", "team"]].drop_duplicates().reset_index(drop=True)
    us["u"] = np.arange(len(us))
    hist = hist.merge(us, on=["season", "team"])
    key_arr = hist.u.to_numpy()
    season_u = us.season.to_numpy(); cluster_u = us.team.to_numpy()
    find["team_seasons"] = int(len(us))

    METRICS = {  # name: (label, numerator, denominator)
        "third_oe": ("Third downs over expected (full model)", "oe3", "att"),
        "third_oe_ytg": ("Third downs over expected (yards to go only)", "oe3_ytg", "att"),
        "third_rate": ("Third-down conversion rate, raw", "conv", "att"),
        "rz_oe": ("Red-zone TD rate over expected", "oerz", "trips"),
        "rz_rate": ("Red-zone TD rate, raw", "td", "trips"),
        "def_third_oe": ("Defense: third downs over expected allowed", "d_oe3", "d_att"),
        "def_rz_oe": ("Defense: red-zone TD rate over expected allowed", "d_oerz", "d_trips"),
        "early_epa": ("Offense EPA per play, 1st and 2nd down (anchor)", "epa_early", "early"),
    }
    masks = [random_split(key_arr, rng) for _ in range(N_SPLITS)]
    odd = (hist.week % 2 == 1).to_numpy()
    seas_val = {}
    stab = {}
    for name, (label, nu, dn) in METRICS.items():
        num, den = hist[nu].to_numpy(float), hist[dn].to_numpy(float)
        sh = split_half(key_arr, num, den, season_u, cluster_u, rng, masks=masks)
        oe_ = split_half(key_arr, num, den, season_u, cluster_u, rng, masks=[odd], n_boot_splits=1, b=B_SPLIT)
        rec = hist[hist.season >= 2022]
        ru = us[us.season >= 2022]
        sub_key = pd.Series(np.arange(len(ru)), index=ru.u.to_numpy())[rec.u.to_numpy()].to_numpy()
        oe22 = split_half(sub_key, rec[nu].to_numpy(float), rec[dn].to_numpy(float), ru.season.to_numpy(), ru.team.to_numpy(), rng,
                          masks=[(rec.week % 2 == 1).to_numpy()], n_boot_splits=1, b=B_SPLIT)
        v, d = unit_values(key_arr, num, den, np.ones(len(key_arr), bool), len(us))
        seas_val[name] = v; seas_val[name + "_n"] = d
        k = k_from_r(sh["r"], sh["n_half"])
        k_lo, k_hi = k_from_r(sh["ci"][1], sh["n_half"]), k_from_r(sh["ci"][0], sh["n_half"])
        per_game = float(np.median(d) / np.median(hist.groupby("u").size()))
        stab[name] = {"label": label, "split_half_r": r3(sh["r"], 3), "split_half_ci": rl(sh["ci"], 3),
                      "odd_even_r": r3(oe_["r"], 3), "odd_even_ci": rl(oe_["ci"], 3),
                      "odd_even_2022_r": r3(oe22["r"], 3), "odd_even_2022_ci": rl(oe22["ci"], 3), "seasons_2022": int(len(ru)),
                      "n_half": r3(sh["n_half"], 1), "per_game": r3(per_game, 2),
                      "k": r3(k, 1), "k_ci": [r3(k_lo, 1), r3(k_hi, 1)],
                      "k_games": r3(k / per_game, 1) if np.isfinite(k) else None,
                      "k_games_ci": [r3(k_lo / per_game, 1) if np.isfinite(k_lo) else None, r3(k_hi / per_game, 1) if np.isfinite(k_hi) else None],
                      "rel_17": r3(reliability(17 * per_game, k), 3), "tau2": sh["tau2"]}
        print(name, stab[name]["split_half_r"], stab[name]["odd_even_r"], stab[name]["odd_even_2022_r"], stab[name]["k_games"])
    val = us.copy()
    for name in METRICS:
        val[name] = seas_val[name]; val[name + "_n"] = seas_val[name + "_n"]
    for name in METRICS:
        y2y = year_to_year(val, name, rng)
        stab[name].update({"yoy_r": r3(y2y["r"], 3), "yoy_ci": rl(y2y["ci"], 3), "yoy_pairs": y2y["pairs"]})
    for s in stab.values():
        s["tau"] = r3(float(np.sqrt(s.pop("tau2"))), 4)
    find["stability"] = stab
    pd.DataFrame(stab).T.to_csv(OUT / "stability.csv")
    val.drop(columns="u").to_csv(OUT / "team_seasons.csv", index=False)

    # noise check: is the season-level spread of third downs over expected more than binomial noise?
    sv = hist.groupby("u").agg(oe=("oe3", "sum"), att=("att", "sum"), xv=("xv", "sum"), season=("season", "first"))
    obs_var = float(np.var(center((sv.oe / sv.att).to_numpy(), sv.season.to_numpy())))
    noise_var = float(np.mean(sv.xv / sv.att ** 2))
    find["third_season_sd"] = r3(np.sqrt(obs_var), 4); find["third_noise_sd"] = r3(np.sqrt(noise_var), 4)
    find["third_signal_share_season"] = r3(max(obs_var - noise_var, 0) / obs_var, 3)
    rv = hist.groupby("u").agg(oe=("oerz", "sum"), n=("trips", "sum"), xv=("xtdv", "sum"), season=("season", "first"))
    r_obs = float(np.var(center((rv.oe / rv.n).to_numpy(), rv.season.to_numpy()))); r_noise = float(np.mean(rv.xv / rv.n ** 2))
    find["rz_season_sd"] = r3(np.sqrt(r_obs), 4); find["rz_noise_sd"] = r3(np.sqrt(r_noise), 4)
    find["rz_signal_share_season"] = r3(max(r_obs - r_noise, 0) / r_obs, 3)

    # ---------------- (e)/(f) halves of a season ----------------
    hist["half"] = np.where(hist.game_no <= EARLY_GAMES, 1, 2)
    agg = {c: (c, "sum") for c in ["att", "oe3", "trips", "oerz", "plays", "epa", "early", "epa_early", "d_plays", "d_epa", "pf", "pa", "win"]}
    H = hist.groupby(["season", "team", "half"]).agg(games=("game_id", "size"), **agg).reset_index()
    H = H.pivot(index=["season", "team"], columns="half")
    H.columns = [f"{a}_{b}" for a, b in H.columns]
    H = H.reset_index()
    H = H[(H.games_1 == EARLY_GAMES) & (H.games_2 >= 7)].reset_index(drop=True)
    for h in (1, 2):
        H[f"t3_{h}"] = H[f"oe3_{h}"] / H[f"att_{h}"]
        H[f"rz_{h}"] = H[f"oerz_{h}"] / H[f"trips_{h}"].where(H[f"trips_{h}"] > 0)
        H[f"epa_{h}"] = H[f"epa_{h}"] / H[f"plays_{h}"]
        H[f"early_{h}"] = H[f"epa_early_{h}"] / H[f"early_{h}"]
        H[f"net_{h}"] = H[f"epa_{h}"] - H[f"d_epa_{h}"] / H[f"d_plays_{h}"]
        H[f"winpct_{h}"] = H[f"win_{h}"] / H[f"games_{h}"]
        H[f"pd_{h}"] = (H[f"pf_{h}"] - H[f"pa_{h}"]) / H[f"games_{h}"]
    H = H.dropna(subset=["rz_1", "rz_2"]).reset_index(drop=True)
    for c in [c for c in H.columns if c.split("_")[0] in ("t3", "rz", "epa", "early", "net", "winpct", "pd")]:
        H[c + "c"] = center(H[c].to_numpy(), H.season.to_numpy())
    H.to_csv(OUT / "halves.csv", index=False)
    trn = H.season <= EB_TRAIN_LAST; tst = ~trn
    find["halves_team_seasons"] = int(len(H)); find["halves_train_n"] = int(trn.sum()); find["halves_test_n"] = int(tst.sum())

    # (e) empirical Bayes: k from the training seasons' split-half, forecast games 9+ from games 1-8 in the test seasons
    eb = {}
    trn_mask_rows = (hist.season <= EB_TRAIN_LAST).to_numpy()
    us_tr = us[us.season <= EB_TRAIN_LAST]
    for name, nu, dn, hcol, ncol in [("third_oe", "oe3", "att", "t3", "att"), ("rz_oe", "oerz", "trips", "rz", "trips")]:
        sub = hist[trn_mask_rows]
        skey = pd.Series(np.arange(len(us_tr)), index=us_tr.u.to_numpy())[sub.u.to_numpy()].to_numpy()
        sh = split_half(skey, sub[nu].to_numpy(float), sub[dn].to_numpy(float), us_tr.season.to_numpy(), us_tr.team.to_numpy(),
                        rng, n_splits=N_SPLITS, n_boot_splits=5, b=100)
        k = k_from_r(sh["r"], sh["n_half"])
        x = H.loc[tst, f"{hcol}_1c"].to_numpy(); yv = H.loc[tst, f"{hcol}_2c"].to_numpy(); n1 = H.loc[tst, f"{ncol}_1"].to_numpy()
        shr = reliability(n1, k) * x
        e_raw, e_shr, e_zero = (yv - x) ** 2, (yv - shr) ** 2, yv ** 2
        teams = H.loc[tst, "team"].to_numpy()
        bs = []
        for i in _boot_units(teams, rng, B_R):
            bs.append([e_shr[i].mean() - e_raw[i].mean(), e_shr[i].mean() - e_zero[i].mean()])
        bs = np.array(bs)
        slope = float(np.sum(x * yv) / np.sum(x * x))
        eb[name] = {"k_train": r3(k, 1), "split_half_train": r3(sh["r"], 3), "mean_reliability": r3(float(np.mean(reliability(n1, k))), 3),
                    "obs_slope": r3(slope, 3), "obs_slope_ci": rl(np.percentile([np.sum(x[i] * yv[i]) / np.sum(x[i] ** 2) for i in _boot_units(teams, rng, B_R)], [2.5, 97.5]), 3),
                    "mse_raw": r3(e_raw.mean(), 6), "mse_shrunk": r3(e_shr.mean(), 6), "mse_zero": r3(e_zero.mean(), 6),
                    "shrunk_minus_raw": rl([e_shr.mean() - e_raw.mean(), *np.percentile(bs[:, 0], [2.5, 97.5])], 6),
                    "shrunk_minus_zero": rl([e_shr.mean() - e_zero.mean(), *np.percentile(bs[:, 1], [2.5, 97.5])], 6),
                    "n": int(tst.sum())}
    find["eb_forecast"] = eb

    # (f) does first-half overperformance predict the second half?
    cl = H.team.to_numpy()
    def block(ycol, base, extra):
        Xb = H[base].to_numpy(); Xf = H[base + extra].to_numpy(); yy = H[ycol].to_numpy()
        coef = boot_coef(yy, Xf, cl, rng)
        return {"oos_r2_base": r3(oos_r2(Xb[trn], yy[trn], Xb[tst], yy[tst]), 4),
                "oos_r2_full": r3(oos_r2(Xf[trn], yy[trn], Xf[tst], yy[tst]), 4),
                "coef": {c: rl(v, 4) for c, v in zip(base + extra, coef[1:])}}
    pred = {
        "third_next_vs_offense": block("t3_2c", ["early_1c"], ["t3_1c"]),
        "rz_next_vs_offense": block("rz_2c", ["early_1c"], ["rz_1c"]),
        "epa2": block("epa_2c", ["early_1c"], ["t3_1c", "rz_1c"]),
        "win2": block("winpct_2c", ["pd_1c"], ["t3_1c", "rz_1c"]),
        "win2_from_wins": block("winpct_2c", ["winpct_1c"], ["t3_1c", "rz_1c"]),
    }
    # simple correlations: first-half overperformance against the change from the first half to the second
    def corr_ci(a, b):
        a = np.asarray(a); b = np.asarray(b)
        r = float(np.corrcoef(a, b)[0, 1])
        bs = [np.corrcoef(a[i], b[i])[0, 1] for i in _boot_units(cl, rng, B_R)]
        return rl([r, *np.percentile(bs, [2.5, 97.5])], 3)
    pred["r_t3_1_t3_2"] = corr_ci(H.t3_1c, H.t3_2c)
    pred["r_rz_1_rz_2"] = corr_ci(H.rz_1c, H.rz_2c)
    pred["r_t3_1_win_change"] = corr_ci(H.t3_1c, H.winpct_2c - H.winpct_1c)
    pred["r_rz_1_win_change"] = corr_ci(H.rz_1c, H.winpct_2c - H.winpct_1c)
    pred["r_t3_1_epa_change"] = corr_ci(H.t3_1c, H.epa_2c - H.epa_1c)
    pred["r_t3_1_winpct_1"] = corr_ci(H.t3_1c, H.winpct_1c)
    # wins per point of margin per game, from these team-season halves
    wpp = ols(H.winpct_2c.to_numpy(), H.pd_2c.to_numpy())[1]
    find["wins_per_point_per_game"] = r3(wpp, 4)
    find["predict"] = pred
    print("predict", json.dumps(pred)[:600])

    # ---------------- (g) the season in progress ----------------
    C = G[G.season == cur]
    c = C.groupby("team").agg(games=("game_id", "size"), att=("att", "sum"), conv=("conv", "sum"), x=("x", "sum"), xv=("xv", "sum"),
                              trips=("trips", "sum"), td=("td", "sum"), xtd=("xtd", "sum"), xtdv=("xtdv", "sum"),
                              plays=("plays", "sum"), epa=("epa", "sum"), win=("win", "sum")).reset_index()
    k3, krz = stab["third_oe"]["k"], stab["rz_oe"]["k"]
    tau3, taurz = stab["third_oe"]["tau"], stab["rz_oe"]["tau"]
    lg3 = float(c.conv.sum() / c.att.sum()); lgx3 = float(c.x.sum() / c.att.sum())
    lgrz = float(c.td.sum() / c.trips.sum()); lgxrz = float(c.xtd.sum() / c.trips.sum())
    c["third_oe_raw"] = (c.conv - c.x) / c.att
    c["rz_oe_raw"] = (c.td - c.xtd) / c.trips
    # centre on this season's league level, as the history was
    c["third_oe"] = c.third_oe_raw - (lg3 - lgx3)
    c["rz_oe"] = c.rz_oe_raw - (lgrz - lgxrz)
    c["third_se"] = np.sqrt(c.xv) / c.att
    c["rz_se"] = np.sqrt(c.xtdv) / c.trips
    c["third_reg"], c["third_post_sd"] = eb_posterior(c.third_oe, c.att, k3, tau3 ** 2)
    c["rz_reg"], c["rz_post_sd"] = eb_posterior(c.rz_oe, c.trips, krz, taurz ** 2)
    c["third_rel"] = reliability(c.att.to_numpy(), k3); c["rz_rel"] = reliability(c.trips.to_numpy(), krz)
    rem = (SEASON_GAMES - c.games).clip(lower=0)
    c["games_left"] = rem
    att_pg, trips_pg = c.att / c.games, c.trips / c.games
    # points over expected per game so far, and the part expected to carry on (regressed), for third downs and red zone
    c["pts_pg_obs"] = att_pg * c.third_oe * v3 + trips_pg * c.rz_oe * vrz
    c["pts_pg_obs_se"] = np.sqrt((att_pg * c.third_se * v3) ** 2 + (trips_pg * c.rz_se * vrz) ** 2)
    c["pts_pg_reg"] = att_pg * c.third_reg * v3 + trips_pg * c.rz_reg * vrz
    c["pts_pg_reg_sd"] = np.sqrt((att_pg * c.third_post_sd * v3) ** 2 + (trips_pg * c.rz_post_sd * vrz) ** 2)
    c["fallback_pts_pg"] = c.pts_pg_obs - c.pts_pg_reg
    c["fallback_wins_rest"] = c.fallback_pts_pg * wpp * rem
    c["epa_play"] = c.epa / c.plays
    c.to_csv(OUT / f"teams_{cur}.csv", index=False)
    # teams whose so-far points over expected sit clearly above zero (95% interval), named alphabetically; if none,
    # the five furthest above, still alphabetically
    above = c[c.pts_pg_obs - 1.96 * c.pts_pg_obs_se > 0]
    named = above if len(above) else c.nlargest(5, "pts_pg_obs")
    below = c[c.pts_pg_obs + 1.96 * c.pts_pg_obs_se < 0]

    def rec(r):
        return {"team": r.team, "games": int(r.games), "games_left": int(r.games_left),
                "third_att": int(r.att), "third_conv": int(r.conv), "third_rate": r3(r.conv / r.att, 3),
                "third_expected": r3(r.x / r.att, 3),
                "third_oe": r3(r.third_oe, 4), "third_oe_ci": rl([r.third_oe - 1.96 * r.third_se, r.third_oe + 1.96 * r.third_se], 4),
                "third_reg": r3(r.third_reg, 4), "third_reg_ci": rl([r.third_reg - 1.96 * r.third_post_sd, r.third_reg + 1.96 * r.third_post_sd], 4),
                "rz_trips": int(r.trips), "rz_td": int(r.td), "rz_rate": r3(r.td / r.trips, 3), "rz_expected": r3(r.xtd / r.trips, 3),
                "rz_oe": r3(r.rz_oe, 4), "rz_oe_ci": rl([r.rz_oe - 1.96 * r.rz_se, r.rz_oe + 1.96 * r.rz_se], 4),
                "rz_reg": r3(r.rz_reg, 4), "rz_reg_ci": rl([r.rz_reg - 1.96 * r.rz_post_sd, r.rz_reg + 1.96 * r.rz_post_sd], 4),
                "pts_pg_obs": r3(r.pts_pg_obs, 2), "pts_pg_obs_ci": rl([r.pts_pg_obs - 1.96 * r.pts_pg_obs_se, r.pts_pg_obs + 1.96 * r.pts_pg_obs_se], 2),
                "pts_pg_reg": r3(r.pts_pg_reg, 2), "pts_pg_reg_ci": rl([r.pts_pg_reg - 1.96 * r.pts_pg_reg_sd, r.pts_pg_reg + 1.96 * r.pts_pg_reg_sd], 2),
                "fallback_pts_pg": r3(r.fallback_pts_pg, 2), "fallback_wins_rest": r3(r.fallback_wins_rest, 2),
                "wins": float(r.win), "epa_play": r3(r.epa_play, 3)}
    find["current"] = {
        "teams": int(len(c)), "games_range": [int(c.games.min()), int(c.games.max())],
        "league_third_rate": r3(lg3, 3), "league_third_expected": r3(lgx3, 3),
        "league_rz_rate": r3(lgrz, 3), "league_rz_expected": r3(lgxrz, 3),
        "third_rel_range": rl([c.third_rel.min(), c.third_rel.max()], 3), "rz_rel_range": rl([c.rz_rel.min(), c.rz_rel.max()], 3),
        "rule": "points over expected per game so far with a 95% interval above zero" if len(above) else "the five teams furthest above expected (none has an interval above zero)",
        "fall_back": [rec(r) for r in named.sort_values("team").itertuples()],
        "bounce_up": [rec(r) for r in below.sort_values("team").itertuples()],
        "third_ci_above_zero": sorted(c[c.third_oe - 1.96 * c.third_se > 0].team.tolist()),
        "rz_ci_above_zero": sorted(c[c.rz_oe - 1.96 * c.rz_se > 0].team.tolist()),
        "third_reg_ci_above_zero": sorted(c[c.third_reg - 1.96 * c.third_post_sd > 0].team.tolist()),
        "max_abs_third_reg": r3(float(c.third_reg.abs().max()), 4), "max_abs_rz_reg": r3(float(c.rz_reg.abs().max()), 4),
    }
    print("current", find["current"]["rule"], [r["team"] for r in find["current"]["fall_back"]], [r["team"] for r in find["current"]["bounce_up"]])

    # ---------------- verdict ----------------
    s3, srz = stab["third_oe"], stab["rz_oe"]
    find["third_label"] = trait_label(s3["rel_17"], s3["split_half_ci"][0], s3["yoy_ci"][0])
    find["rz_label"] = trait_label(srz["rel_17"], srz["split_half_ci"][0], srz["yoy_ci"][0])
    luck = ("mostly luck", "almost all luck", "no measurable skill")
    find["prior_held_third"] = find["third_label"] in luck
    find["prior_held_rz"] = find["rz_label"] in luck
    c3 = pred["third_next_vs_offense"]["coef"]["t3_1c"]
    find["third_beyond_offense"] = bool(c3[1] > 0)
    w = pred["win2"]["coef"]
    find["first_half_edge_costs_wins"] = bool(w["t3_1c"][2] < 0 or w["rz_1c"][2] < 0)
    find["first_half_third_adds_wins"] = bool(w["t3_1c"][1] > 0)

    figures(find, H, c, cal, cal_y, by_start, cur, through_week)
    (OUT / "findings.json").write_text(json.dumps(find, indent=1))
    print("written", OUT)


# =====================================================================================================
# Figures
# =====================================================================================================
def figures(f, H, c, cal, cal_y, by_start, cur, wk):
    st = f["stability"]
    order = ["early_epa", "third_rate", "third_oe_ytg", "third_oe", "def_third_oe", "rz_rate", "rz_oe", "def_rz_oe"]
    # 1. hero: within-season and year-to-year r for each number
    fig, ax = plt.subplots(figsize=(9.4, 5.4))
    yy = np.arange(len(order))[::-1]
    for y_, m in zip(yy, order):
        s = st[m]
        ax.plot(s["split_half_ci"], [y_ + 0.14] * 2, color=plot.ACCENT, lw=2.2, alpha=0.55)
        ax.plot(s["split_half_r"], y_ + 0.14, "o", color=plot.ACCENT, ms=7)
        ax.plot(s["yoy_ci"], [y_ - 0.14] * 2, color=plot.ACCENT2, lw=2.2, alpha=0.55)
        ax.plot(s["yoy_r"], y_ - 0.14, "s", color=plot.ACCENT2, ms=6)
    ax.axvline(0, color=plot.SOFT, lw=1)
    ax.set_yticks(yy); ax.set_yticklabels([st[m]["label"] for m in order], fontsize=8.8)
    ax.set_xlabel("Correlation, seasons centred, 95% interval resampling franchises")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=plot.ACCENT, label="Split-half, within a season"),
                       plt.Line2D([], [], marker="s", ls="", color=plot.ACCENT2, label="Year to year")],
              loc="lower right", fontsize=8.5, frameon=True, facecolor=plot.PLATE, edgecolor=plot.GRID)
    title = f"Third downs over expected: {f['third_label']}. Red-zone TD rate: {f['rz_label']}"
    plot.finish(fig, ax, title, f"Offense unless marked, {f['team_seasons']} team-seasons {f['seasons']}", OUT / "repeatability.png", source=SRC)

    # 2. calibration of the third-down model on the test seasons
    fig, ax = plt.subplots(figsize=(7.4, 6))
    ax.plot([0, 1], [0, 1], color=plot.SOFT, ls="--", lw=1)
    ax.plot(cal_y.pred, cal_y.obs, "s-", color=plot.ACCENT2, ms=5, lw=1.4, label=f"Yards to go only (Brier {f['third_model']['brier_ytg']:.4f})")
    ax.plot(cal.pred, cal.obs, "o-", color=plot.ACCENT, ms=6, lw=2, label=f"Full model (Brier {f['third_model']['brier_full']:.4f})")
    ax.set_xlim(0, 0.9); ax.set_ylim(0, 0.9)
    ax.set_xlabel("Predicted conversion chance (decile mean)"); ax.set_ylabel("Share converted")
    ax.legend(loc="upper left", fontsize=8.5)
    ax.text(0.88, 0.05, f"League rate alone: Brier {f['third_model']['brier_const']:.4f}", ha="right", fontsize=8.5, color=plot.MUTED)
    plot.finish(fig, ax, "The third-down model is calibrated out of sample",
                f"Fit on {f['model_train']}, scored on {f['third_model']['test_n']:,} third downs in {f['model_test']}", OUT / "third_down_calibration.png", source=SRC)

    # 3. red-zone expectation by start yard line
    fig, ax = plt.subplots(figsize=(8.4, 5))
    b = by_start[by_start.start <= 20]
    ax.bar(b.start, b.td_rate, color=plot.GRID, edgecolor=plot.SOFT, width=0.8, label="Observed TD rate")
    ax.plot(b.start, b.expected, color=plot.ACCENT, lw=2.4, label="Model")
    ax.set_xlabel("Trip start: yards from the end zone at the first snap inside the 20"); ax.set_ylabel("Share of trips ending in a touchdown")
    ax.set_xlim(0.3, 20.7); ax.legend(loc="upper right", fontsize=8.5)
    ea = f["rz_model"]["expected_at"]
    ax.set_xticks([1, 5, 10, 15, 20])
    plot.finish(fig, ax, f"A trip that starts at the 1 scores a touchdown {100 * ea['1']:.0f}% of the time; at the 20, {100 * ea['20']:.0f}%",
                f"{f['model_train'].split('-')[0]}-{f['seasons'].split('-')[1]} trips; Brier skill over the league rate in {f['model_test']}: {f['rz_model']['brier_skill_vs_const']:.3f}",
                OUT / "red_zone_start.png", source=SRC)

    # 4. first half against second half
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, a, bcol, lab, key in [(axes[0], "t3_1c", "t3_2c", "Third downs over expected per attempt", "r_t3_1_t3_2"),
                                  (axes[1], "rz_1c", "rz_2c", "Red-zone TD rate over expected per trip", "r_rz_1_rz_2")]:
        ax.scatter(H[a], H[bcol], s=8, color=plot.ACCENT, alpha=0.35, lw=0)
        xs = np.linspace(H[a].quantile(0.01), H[a].quantile(0.99), 10)
        sl = np.sum(H[a] * H[bcol]) / np.sum(H[a] ** 2)
        ax.plot(xs, xs, color=plot.SOFT, ls="--", lw=1, label="Carries over in full")
        r = f["predict"][key]
        ax.plot(xs, sl * xs, color=plot.ACCENT2, lw=2.2, label=f"Seen: {sl:.2f} of it carries (r = {r[0]:.2f}, {r[1]:.2f} to {r[2]:.2f})")
        ax.axhline(0, color=plot.SOFT, lw=0.8); ax.axvline(0, color=plot.SOFT, lw=0.8)
        ax.set_xlabel(f"{lab}, games 1-{f['early_games']}", fontsize=9.5); ax.set_ylabel(f"Same, games {f['early_games'] + 1} on", fontsize=9.5)
        ax.legend(loc="upper left", fontsize=8)
    plot.finish(fig, axes[0], "How much of a first-half edge survives the second half",
                f"{f['halves_team_seasons']} team-seasons {f['seasons']}, seasons centred", OUT / "halves.png", source=SRC)

    # 5. the season in progress: observed and regressed points over expected per game, alphabetical
    d = c.sort_values("team", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 9.6))
    yv = np.arange(len(d))
    named = {r["team"] for r in f["current"]["fall_back"]}
    lo, hi = d.pts_pg_obs - 1.96 * d.pts_pg_obs_se, d.pts_pg_obs + 1.96 * d.pts_pg_obs_se
    ax.hlines(yv + 0.16, lo, hi, color=plot.SOFT, lw=1.6)
    ax.plot(d.pts_pg_obs, yv + 0.16, "o", color=plot.MUTED, ms=5, label="So far, 95% interval (chance alone)")
    rlo, rhi = d.pts_pg_reg - 1.96 * d.pts_pg_reg_sd, d.pts_pg_reg + 1.96 * d.pts_pg_reg_sd
    ax.hlines(yv - 0.16, rlo, rhi, color=plot.ACCENT, lw=2.2, alpha=0.6)
    ax.plot(d.pts_pg_reg, yv - 0.16, "D", color=plot.ACCENT, ms=5, label="Regressed: what to expect from here, 95% interval")
    ax.axvline(0, color=plot.SOFT, lw=1)
    ax.set_yticks(yv); ax.set_yticklabels(d.team, fontsize=8.5)
    for t in ax.get_yticklabels():
        if t.get_text() in named:
            t.set_color(plot.ACCENT2); t.set_fontweight("bold")
    ax.grid(axis="y", visible=False); ax.set_ylim(-0.8, len(d) - 0.2)
    ax.set_xlabel("Points per game above expected from third downs and red-zone trips")
    ax.legend(loc="lower right", fontsize=8, frameon=True, facecolor=plot.PLATE, edgecolor=plot.GRID)
    plot.finish(fig, ax, f"{cur}: third-down and red-zone edges shrink toward zero",
                f"Through Week {wk}, teams in alphabetical order; orange: furthest above expected so far", OUT / f"teams_{cur}.png", source=SRC)


if __name__ == "__main__":
    main()
