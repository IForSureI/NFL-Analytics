"""14 Explosive Plays: skill or luck, and what are they worth?

The question: coaches talk about explosive plays as if they decide games, and analysts often call them noisy. Three
questions, stated before the results:
  (1) Repeatability. Is a team's explosive-play rate (offense, and allowed on defense) as repeatable as its EPA per
      play on the other, non-explosive plays? Split-half within a season (random game splits) and year to year.
  (2) Value. How much of a team's net EPA per play, and of its point differential, comes from explosive plays?
  (3) Prediction. Does explosive rate predict next season's EPA per play beyond EPA per play itself, out of sample?
      Fit on the 2018-2022 seasons, tested on the 2023-2025 seasons as the outcome.
My bet going in: explosive plays carry a large share of the margin, but the rate is mostly luck, so it repeats less than
efficiency on the other plays and adds nothing to a forecast once EPA is known.

Definition: an explosive play is a designed run of 10+ yards or a dropback (pass, sack or scramble) of 20+ yards, the
same cut-offs as the weekly database. Plays are regular-season runs and dropbacks with an EPA and a down, two-point
tries left out.

Data: nflverse play-by-play 2018-2026 (nflfastR EPA), regular season. 2026 (in progress) is used only for the
current-season table.
Run: python -m projects.explosive_plays
"""
from __future__ import annotations

import datetime as dt
import json
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from nflan import data, plot
from projects.metric_stability_atlas import N_SPLITS, k_from_r, make_rows, reliability, split_half, yoy

OUT = Path("reports/14-explosive-plays")
SRC = "Data: nflverse play-by-play (nflfastR EPA), regular seasons. Chart: Dylan Fanelli"
FIRST = 2018
TRAIN_LAST = 2022            # fit on seasons 2018-2022; the test outcomes are seasons 2023-2025
RUN_CUT, PASS_CUT = 10, 20   # yards
EARLY_GAMES = 8
B = 1000
MIN_HALF, MIN_SEASON = 50, 300
FRANCHISE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
COLS = ["season", "season_type", "week", "game_id", "posteam", "defteam", "home_team", "away_team", "home_score", "away_score",
        "play_type", "epa", "down", "qb_dropback", "yards_gained", "two_point_attempt"]


# =====================================================================================================
# Engine (pure functions; tested on made-up data in tests/test_explosive_plays.py)
# =====================================================================================================
def flag_explosive(dropback, yards, run_cut: float = RUN_CUT, pass_cut: float = PASS_CUT, any_cut: float | None = None) -> np.ndarray:
    """True for an explosive play: a dropback of pass_cut+ yards or a run of run_cut+ yards (or any play of any_cut+)."""
    dropback = np.asarray(dropback, float) == 1
    y = np.asarray(yards, float)
    if any_cut is not None:
        return np.nan_to_num(y, nan=-99) >= any_cut
    y = np.nan_to_num(y, nan=-99)
    return np.where(dropback, y >= pass_cut, y >= run_cut)


def side_game_sums(s: pd.DataFrame, side: str) -> pd.DataFrame:
    """Per team-game sums for one side of the ball. s needs season, week, game_id, posteam, defteam, epa, dropback, expl."""
    team = "posteam" if side == "off" else "defteam"
    d = s.assign(one=1.0, ex=s.expl.astype(float), non=(~s.expl).astype(float),
                 epa_ex=s.epa * s.expl, epa_non=s.epa * (~s.expl),
                 db=s.dropback.astype(float), run=(1 - s.dropback).astype(float),
                 ex_db=(s.expl & (s.dropback == 1)).astype(float), ex_run=(s.expl & (s.dropback == 0)).astype(float))
    g = d.groupby(["season", "week", "game_id", team])[["one", "epa", "ex", "non", "epa_ex", "epa_non", "db", "run", "ex_db", "ex_run"]].sum()
    return g.reset_index().rename(columns={team: "team"})


def metric_frames(g: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The unit-game num/den tables for each metric of one side (input: side_game_sums)."""
    k = ["season", "week", "game_id", "team"]
    return {"epa": g[k].assign(num=g.epa, den=g.one),
            "expl_rate": g[k].assign(num=g.ex, den=g.one),
            "non_epa": g[k].assign(num=g.epa_non, den=g.non),
            "expl_pass_rate": g[k].assign(num=g.ex_db, den=g.db),
            "expl_run_rate": g[k].assign(num=g.ex_run, den=g.run),
            "epa_per_expl": g[k].assign(num=g.epa_ex, den=g.ex)}


def season_table(off: pd.DataFrame, de: pd.DataFrame, res: pd.DataFrame) -> pd.DataFrame:
    """One row per team-season: offense and defense rates, the per-play explosive / non-explosive EPA components, and
    point differential per game. off and de come from side_game_sums; res has season, team, margin."""
    cols = ["one", "epa", "ex", "non", "epa_ex", "epa_non"]
    o = off.groupby(["season", "team"])[cols].sum(); d = de.groupby(["season", "team"])[cols].sum()
    t = pd.DataFrame(index=o.index)
    for nm, x in (("off", o), ("def", d)):
        t[f"{nm}_plays"] = x.one
        t[f"{nm}_epa"] = x.epa / x.one
        t[f"{nm}_expl_rate"] = x.ex / x.one
        t[f"{nm}_non_epa"] = x.epa_non / x.non
        t[f"{nm}_comp_expl"] = x.epa_ex / x.one        # EPA from explosive plays, per play
        t[f"{nm}_comp_non"] = x.epa_non / x.one        # EPA from the other plays, per play
        t[f"{nm}_expl_n"] = x.ex
    r = res.groupby(["season", "team"]).agg(games=("margin", "size"), margin=("margin", "mean"))
    t = t.join(r, how="inner")
    t["net_epa"] = t.off_epa - t.def_epa
    t["net_comp_expl"] = t.off_comp_expl - t.def_comp_expl
    t["net_comp_non"] = t.off_comp_non - t.def_comp_non
    t["net_expl_pg"] = (t.off_expl_n - t.def_expl_n) / t.games
    t["net_non_epa"] = t.off_non_epa - t.def_non_epa
    t["net_expl_rate"] = t.off_expl_rate - t.def_expl_rate
    return t.reset_index()


def cov_shares(total, parts) -> list[float]:
    """Share of the variance of total that each additive part carries: cov(part, total) / var(total). Sums to 1."""
    total = np.asarray(total, float)
    v = np.var(total)
    return [float(np.cov(np.asarray(p, float), total, bias=True)[0, 1] / v) for p in parts]


def ols(X, y):
    X = np.column_stack([np.ones(len(y)), np.asarray(X, float).reshape(len(y), -1)])
    return np.linalg.lstsq(X, np.asarray(y, float), rcond=None)[0]


def pratt(X, y) -> tuple[list[float], float]:
    """Pratt's split of R^2: beta_j * cov(x_j, y) / var(y) for each column. The parts sum to R^2."""
    X = np.asarray(X, float).reshape(len(y), -1); y = np.asarray(y, float)
    b = ols(X, y)[1:]
    vy = np.var(y)
    parts = [float(b[j] * np.cov(X[:, j], y, bias=True)[0, 1] / vy) for j in range(X.shape[1])]
    return parts, float(sum(parts))


def oos_r2(Xtr, ytr, Xte, yte) -> float:
    """Out-of-sample R^2 of an OLS fit on train, scored on test against the train mean."""
    b = ols(Xtr, ytr)
    Xt = np.column_stack([np.ones(len(yte)), np.asarray(Xte, float).reshape(len(yte), -1)])
    sse = np.sum((np.asarray(yte, float) - Xt @ b) ** 2)
    sst = np.sum((np.asarray(yte, float) - np.mean(ytr)) ** 2)
    return float(1 - sse / sst)


def _group_index(groups):
    g = pd.Series(np.arange(len(groups))).groupby(np.asarray(groups)).apply(lambda s: s.to_numpy())
    return list(g.values)


def boot_groups(fn, n_rows: int, groups, b: int = B, seed: int = 7):
    """Point value of fn(all rows) and a 95% interval from resampling whole groups (fn takes a row index array).
    fn may return a scalar or a 1-d array; the interval is per element."""
    rng = np.random.default_rng(seed)
    mem = _group_index(groups)
    point = np.asarray(fn(np.arange(n_rows)), float)
    draws = np.array([fn(np.concatenate([mem[j] for j in rng.integers(0, len(mem), len(mem))])) for _ in range(b)], float)
    lo, hi = np.nanpercentile(draws, [2.5, 97.5], axis=0)
    if point.ndim == 0:
        return [float(point), float(lo), float(hi)]
    return [[float(p), float(l), float(h)] for p, l, h in zip(point, lo, hi)]


def paired_yoy_diff(a, a_next, b_, b_next, groups, b: int = B, seed: int = 7):
    """r(a, a_next) - r(b, b_next) on the same pairs, with a 95% interval resampling groups (teams)."""
    a, a_next, b_, b_next = (np.asarray(x, float) for x in (a, a_next, b_, b_next))
    f = lambda i: np.corrcoef(a[i], a_next[i])[0, 1] - np.corrcoef(b_[i], b_next[i])[0, 1]
    return boot_groups(f, len(a), groups, b, seed)


def oos_compare(tr: pd.DataFrame, te: pd.DataFrame, y: str, base: list[str], full: list[str], b: int = B, seed: int = 7):
    """Out-of-sample R^2 of the base and full models and their difference, with a 95% interval that resamples teams
    in both the training and the test seasons (the model is refit on every draw)."""
    r_base = oos_r2(tr[base], tr[y], te[base], te[y]); r_full = oos_r2(tr[full], tr[y], te[full], te[y])
    rng = np.random.default_rng(seed)
    mtr, mte = _group_index(tr.team), _group_index(te.team)
    d = []
    for _ in range(b):
        i = np.concatenate([mtr[j] for j in rng.integers(0, len(mtr), len(mtr))])
        k = np.concatenate([mte[j] for j in rng.integers(0, len(mte), len(mte))])
        a, c = tr.iloc[i], te.iloc[k]
        d.append(oos_r2(a[full], a[y], c[full], c[y]) - oos_r2(a[base], a[y], c[base], c[y]))
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"r2_base": round(r_base, 4), "r2_full": round(r_full, 4), "delta": [round(r_full - r_base, 4), round(float(lo), 4), round(float(hi), 4)]}


def centre(df: pd.DataFrame, cols, by: str = "season") -> pd.DataFrame:
    """Subtract each season's mean from each column (league trends are not team signal)."""
    out = df.copy()
    for c in cols:
        out[c] = out[c] - out.groupby(by)[c].transform("mean")
    return out


def next_season_pairs(t: pd.DataFrame, cols) -> pd.DataFrame:
    """Each team-season with the same franchise's next season (suffix _next), both seasons centred."""
    c = centre(t, cols)
    nx = c[["season", "team"] + list(cols)].assign(season=c.season - 1)
    return c.merge(nx, on=["season", "team"], suffixes=("", "_next"))


# =====================================================================================================
# Study
# =====================================================================================================
SIDES = {"off": "Offense", "def": "Defense"}
METRICS = {"epa": "EPA/play (all plays)", "expl_rate": "Explosive-play rate", "non_epa": "EPA/play on non-explosive plays",
           "expl_pass_rate": "Explosive rate, dropbacks (20+)", "expl_run_rate": "Explosive rate, designed runs (10+)",
           "epa_per_expl": "EPA per explosive play"}


def load_plays(seasons) -> pd.DataFrame:
    p = data.load_pbp(seasons, columns=COLS)
    p = p[(p.season_type == "REG") & p.play_type.isin(["run", "pass"]) & p.epa.notna() & p.down.notna() & (p.two_point_attempt != 1)].copy()
    for c in ("posteam", "defteam", "home_team", "away_team"):
        p[c] = p[c].replace(FRANCHISE)
    p["dropback"] = (p.qb_dropback == 1).astype(int)
    return p


def results(p: pd.DataFrame) -> pd.DataFrame:
    g = p.drop_duplicates("game_id")[["season", "game_id", "home_team", "away_team", "home_score", "away_score"]]
    return pd.concat([g.assign(team=g.home_team, margin=g.home_score - g.away_score),
                      g.assign(team=g.away_team, margin=g.away_score - g.home_score)])[["season", "game_id", "team", "margin"]]


def stability(frames: dict, last: int) -> dict:
    """Split-half and year-to-year r for every side x metric, seasons FIRST..last-1."""
    out = {}
    for side, fr in frames.items():
        for m, df in fr.items():
            name = f"{side}_{m}"
            d = df[(df.season >= FIRST) & (df.season < last) & (df.den > 0)]
            rows = make_rows(d, "num", "den", unit="team")
            mh, ms = (8, 40) if m == "epa_per_expl" else (MIN_HALF if m in ("epa", "expl_rate", "non_epa") else 25, MIN_SEASON if m in ("epa", "expl_rate", "non_epa") else 150)
            sh = split_half(rows, mh, np.random.default_rng(zlib.crc32(name.encode())))
            k = k_from_r(sh["r"], sh["n_half"]); k_lo, k_hi = k_from_r(sh["r_ci"][1], sh["n_half"]), k_from_r(sh["r_ci"][0], sh["n_half"])
            g = d.groupby(["season", "team"]).agg(den=("den", "sum"), n=("den", "size"))
            vpg = float((g.den / g.n).median())
            y = yoy(rows, ms, b=B, seed=zlib.crc32(name.encode()) % 1000)
            fin = lambda x, dd=1: round(x, dd) if np.isfinite(x) else None
            out[name] = {"side": SIDES[side], "metric": m, "label": f"{SIDES[side]}: {METRICS[m]}",
                         "split_half_r": round(sh["r"], 3), "split_half_ci": [round(x, 3) for x in sh["r_ci"]], "odd_even_r": round(sh["r_odd_even"], 3),
                         "half_sample": round(sh["n_half"], 1), "k": fin(k), "per_game": round(vpg, 2),
                         "k_games": fin(k / vpg), "k_games_ci": [fin(k_lo / vpg), fin(k_hi / vpg)],
                         "rel_full_season": round(float(reliability(17 * vpg, k)), 3),
                         "yoy_r": round(y["r"], 3), "yoy_ci": [round(x, 3) for x in y["r_ci"]], "yoy_pairs": y["pairs"], "team_seasons": sh["units"]}
            print(name, out[name]["split_half_r"], out[name]["k_games"], out[name]["yoy_r"])
    return out


def repeat_compare(t: pd.DataFrame) -> dict:
    """Paired year-to-year comparisons on the same team-season pairs, and explosive rate beyond non-explosive EPA."""
    out = {}
    for s in ("off", "def"):
        cols = [f"{s}_expl_rate", f"{s}_non_epa", f"{s}_epa"]
        pr = next_season_pairs(t, cols)
        d = paired_yoy_diff(pr[f"{s}_expl_rate"], pr[f"{s}_expl_rate_next"], pr[f"{s}_non_epa"], pr[f"{s}_non_epa_next"], pr.team, seed=21)
        out[f"{s}_expl_minus_non_yoy"] = [round(x, 3) for x in d]
        # the part of the explosive rate that non-explosive efficiency does not explain, within each season
        c = centre(t, cols)
        b = np.polyfit(c[f"{s}_non_epa"], c[f"{s}_expl_rate"], 1)
        c["resid"] = c[f"{s}_expl_rate"] - np.polyval(b, c[f"{s}_non_epa"])
        rp = c[["season", "team", "resid"]].merge(c[["season", "team", "resid"]].assign(season=c.season - 1), on=["season", "team"], suffixes=("", "_next"))
        f = lambda i: np.corrcoef(rp.resid.to_numpy()[i], rp.resid_next.to_numpy()[i])[0, 1]
        out[f"{s}_resid_yoy"] = [round(x, 3) for x in boot_groups(f, len(rp), rp.team, seed=22)]
        out[f"{s}_expl_vs_non_r"] = round(float(np.corrcoef(c[f"{s}_non_epa"], c[f"{s}_expl_rate"])[0, 1]), 3)
        out["pairs"] = int(len(pr))
    return out


def value(t: pd.DataFrame, plays: pd.DataFrame) -> dict:
    """How much of net EPA per play and point differential comes from explosive plays."""
    c = centre(t, ["net_epa", "net_comp_expl", "net_comp_non", "off_epa", "off_comp_expl", "off_comp_non", "def_epa", "def_comp_expl",
                   "def_comp_non", "margin", "net_expl_pg", "net_non_epa", "net_expl_rate"])
    out = {"team_seasons": int(len(c))}
    for nm, (tot, a, b_) in {"net": ("net_epa", "net_comp_expl", "net_comp_non"), "off": ("off_epa", "off_comp_expl", "off_comp_non"),
                             "def": ("def_epa", "def_comp_expl", "def_comp_non")}.items():
        T, A, Bc = c[tot].to_numpy(), c[a].to_numpy(), c[b_].to_numpy()
        out[f"{nm}_epa_share_expl"] = [round(x, 3) for x in boot_groups(lambda i: cov_shares(T[i], [A[i]])[0], len(c), c.team, seed=31)]
    # point differential per game on the two per-play components (Pratt split of R^2)
    X = c[["net_comp_expl", "net_comp_non"]].to_numpy(); y = c.margin.to_numpy()
    f = lambda i: [*pratt(X[i], y[i])[0], pratt(X[i], y[i])[1]]
    pe, pn, r2 = boot_groups(f, len(c), c.team, seed=32)
    out["margin_pratt_expl"] = [round(x, 3) for x in pe]; out["margin_pratt_non"] = [round(x, 3) for x in pn]; out["margin_r2"] = [round(x, 3) for x in r2]
    out["margin_share_of_explained_expl"] = round(pe[0] / r2[0], 3)
    # points of margin per game for one more net explosive play per game, holding non-explosive EPA per play fixed
    X2 = c[["net_expl_pg", "net_non_epa"]].to_numpy()
    out["points_per_net_explosive"] = [round(x, 3) for x in boot_groups(lambda i: ols(X2[i], y[i])[1], len(c), c.team, seed=33)]
    out["points_per_010_non_epa"] = [round(x / 10, 3) for x in boot_groups(lambda i: ols(X2[i], y[i])[2], len(c), c.team, seed=33)]
    out["sd_net_expl_pg"] = round(float(c.net_expl_pg.std()), 3)
    out["sd_net_non_epa"] = round(float(c.net_non_epa.std()), 4)
    out["corr_expl_comp_non_comp"] = round(float(np.corrcoef(c.net_comp_expl, c.net_comp_non)[0, 1]), 3)
    # play-level facts
    pl = plays
    out["share_plays_explosive"] = round(float(pl.expl.mean()), 4)
    out["epa_per_explosive"] = round(float(pl.epa[pl.expl].mean()), 3)
    out["epa_per_non_explosive"] = round(float(pl.epa[~pl.expl].mean()), 3)
    pos = pl.epa.clip(lower=0)
    out["share_positive_epa_from_explosive"] = round(float(pos[pl.expl].sum() / pos.sum()), 3)
    out["explosive_per_team_game"] = round(float(pl.expl.sum() / (pl.groupby(["game_id", "posteam"]).ngroups)), 2)
    return out


def predict(t: pd.DataFrame, last: int, seed: int = 41) -> dict:
    """Season t predicts EPA per play in season t+1. Fit on pairs inside 2018-2022, test on outcomes 2023-2025."""
    out = {}
    for s in ("off", "def", "net"):
        e, x, n = (f"{s}_epa", f"{s}_expl_rate", f"{s}_non_epa")
        pr = next_season_pairs(t[t.season < last], [e, x, n])
        tr = pr[pr.season + 1 <= TRAIN_LAST]; te = pr[pr.season + 1 > TRAIN_LAST]
        y = e + "_next"
        res = {"n_train": int(len(tr)), "n_test": int(len(te))}
        for nm, cols in {"epa": [e], "expl": [x], "non": [n], "epa_expl": [e, x], "non_expl": [n, x]}.items():
            res[f"r2_{nm}"] = round(oos_r2(tr[cols], tr[y], te[cols], te[y]), 4)
        res["add_expl_to_epa"] = oos_compare(tr, te, y, [e], [e, x], seed=seed)
        res["split_vs_epa"] = oos_compare(tr, te, y, [e], [n, x], seed=seed + 1)
        b = ols(tr[[e, x]], tr[y])
        res["train_coef_expl"] = round(float(b[2]), 4)
        bb = boot_groups(lambda i: ols(tr[[e, x]].to_numpy()[i], tr[y].to_numpy()[i])[2], len(tr), tr.team, seed=seed + 2)
        res["train_coef_expl_ci"] = [round(bb[1], 4), round(bb[2], 4)]
        res["train_coef_expl_per_1pt"] = round(float(b[2]) / 100, 4)      # next-season EPA/play per +1 point of explosive rate
        # robustness: every outcome season left out in turn, fit on the rest (uses later seasons to predict earlier ones)
        sse0 = sse1 = sst = 0.0
        for ys in sorted(pr.season.unique() + 1):
            a, c = pr[pr.season + 1 != ys], pr[pr.season + 1 == ys]
            for cols, acc in (([e], 0), ([e, x], 1)):
                bta = ols(a[cols], a[y]); pred = np.column_stack([np.ones(len(c)), c[cols].to_numpy()]) @ bta
                if acc == 0:
                    sse0 += float(((c[y] - pred) ** 2).sum())
                else:
                    sse1 += float(((c[y] - pred) ** 2).sum())
            sst += float(((c[y] - a[y].mean()) ** 2).sum())
        res["loso_r2_epa"] = round(1 - sse0 / sst, 4); res["loso_r2_epa_expl"] = round(1 - sse1 / sst, 4)
        out[s] = res
    return out


def within_season(off: pd.DataFrame, de: pd.DataFrame, last: int, seed: int = 51) -> dict:
    """First 8 games predict EPA per play over games 9 on, same split of seasons (fit 2018-2022, test 2023-2025)."""
    out = {}
    for s, g in (("off", off), ("def", de)):
        g = g[(g.season >= FIRST) & (g.season < last)].sort_values(["season", "team", "week"]).copy()
        g["n"] = g.groupby(["season", "team"]).cumcount()
        a = g[g.n < EARLY_GAMES].groupby(["season", "team"])[["one", "epa", "ex", "non", "epa_non"]].sum()
        r = g[g.n >= EARLY_GAMES].groupby(["season", "team"])[["one", "epa"]].sum()
        j = pd.DataFrame({"epa": a.epa / a.one, "expl": a.ex / a.one, "non": a.epa_non / a.non, "rest": r.epa / r.one}).dropna().reset_index()
        j = centre(j, ["epa", "expl", "non", "rest"])
        tr, te = j[j.season <= TRAIN_LAST], j[j.season > TRAIN_LAST]
        res = {"n_train": int(len(tr)), "n_test": int(len(te)), "r2_epa": round(oos_r2(tr[["epa"]], tr.rest, te[["epa"]], te.rest), 4),
               "r2_expl": round(oos_r2(tr[["expl"]], tr.rest, te[["expl"]], te.rest), 4)}
        res["add_expl_to_epa"] = oos_compare(tr, te, "rest", ["epa"], ["epa", "expl"], seed=seed)
        out[s] = res
    return out


DEFS = [("base", "Run 10+, dropback 20+ (the study's definition)", dict()),
        ("run12_pass25", "Run 12+, dropback 25+", dict(run_cut=12, pass_cut=25)),
        ("run15_pass25", "Run 15+, dropback 25+", dict(run_cut=15, pass_cut=25)),
        ("any20", "Any play 20+", dict(any_cut=20)),
        ("any15", "Any play 15+", dict(any_cut=15))]


def robustness_defs(p: pd.DataFrame, res: pd.DataFrame, last: int) -> list[dict]:
    """The headline tests under other explosive cut-offs: year-to-year r of the rate and of non-explosive EPA, and the
    out-of-sample gain from adding the rate to EPA."""
    rows = []
    for key, lab, kw in DEFS:
        q = p.assign(expl=flag_explosive(p.dropback, p.yards_gained, **kw))
        o, d = side_game_sums(q, "off"), side_game_sums(q, "def")
        t = season_table(o, d, res)
        t = t[t.season < last]
        row = {"definition": key, "label": lab, "share_plays": round(float(q[q.season < last].expl.mean()), 4)}
        for s in ("off", "def"):
            pr = next_season_pairs(t, [f"{s}_expl_rate", f"{s}_non_epa"])
            row[f"{s}_yoy_expl"] = round(float(np.corrcoef(pr[f"{s}_expl_rate"], pr[f"{s}_expl_rate_next"])[0, 1]), 3)
            row[f"{s}_yoy_non"] = round(float(np.corrcoef(pr[f"{s}_non_epa"], pr[f"{s}_non_epa_next"])[0, 1]), 3)
        c = centre(t, ["net_epa", "net_comp_expl"])
        row["net_epa_share_expl"] = round(cov_shares(c.net_epa, [c.net_comp_expl])[0], 3)
        pr = predict(t, last)
        row["off_oos_gain"] = pr["off"]["add_expl_to_epa"]["delta"][0]
        row["def_oos_gain"] = pr["def"]["add_expl_to_epa"]["delta"][0]
        row["net_oos_gain"] = pr["net"]["add_expl_to_epa"]["delta"][0]
        row["off_oos_gain_ci"] = pr["off"]["add_expl_to_epa"]["delta"][1:]
        rows.append(row)
        print("def", key, row)
    return rows


def current(off, de, stab, cur) -> pd.DataFrame:
    """The season in progress: each team's explosive rate and non-explosive EPA, raw and regressed by the k above."""
    rows = []
    for s, g in (("off", off), ("def", de)):
        x = g[g.season == cur].groupby("team")[["one", "ex", "non", "epa_non", "epa"]].sum()
        for m, num, den in (("expl_rate", x.ex, x.one), ("non_epa", x.epa_non, x.non), ("epa", x.epa, x.one)):
            raw = num / den
            k = stab[f"{s}_{m}"]["k"] or np.inf
            rel = np.asarray(reliability(den.to_numpy(), k)) if np.isfinite(k) else np.zeros(len(den))
            mu = float(num.sum() / den.sum())
            rows.append(pd.DataFrame({"team": raw.index, "col": f"{s}_{m}", "raw": raw.to_numpy(), "regressed": mu + rel * (raw.to_numpy() - mu),
                                      "share_signal": rel}))
    w = pd.concat(rows).pivot(index="team", columns="col", values=["raw", "regressed", "share_signal"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    return w.reset_index()


def pull_info(paths) -> dict:
    return {p.name: dt.date.fromtimestamp(p.stat().st_mtime).isoformat() for p in paths if p.exists()}


# ------------------------------------------- figures -------------------------------------------
def finish_panels(fig, title, subtitle, path, source=SRC):
    """plot.finish for a figure with side-by-side panels: the title and subtitle span the figure, not one panel."""
    fig.tight_layout(rect=(0, 0.03, 1, 0.88))
    fig.text(0.01, 0.965, title, fontfamily=plot.DISPLAY, fontweight="bold", fontsize=12, color=plot.INK, va="top")
    fig.text(0.01, 0.905, subtitle, color=plot.MUTED, fontsize=10, style="italic", va="top")
    fig.text(0.01, 0.005, source, color=plot.MUTED, fontsize=8, ha="left", va="bottom")
    fig.text(0.99, 0.005, Path(path).parent.name.split("-")[0], color=plot.ACCENT, fontsize=13, ha="right", va="bottom", fontfamily=plot.DISPLAY, fontweight="bold")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def fig_repeat(stab, path, last):
    order = ["epa", "non_epa", "expl_rate", "expl_pass_rate", "expl_run_rate", "epa_per_expl"]
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 5.0), sharey=True)
    for ax, key, ttl in ((axes[0], "split_half", "Within a season (split halves)"), (axes[1], "yoy", "Season to next season")):
        for j, (s, col, dy) in enumerate((("off", plot.ACCENT, -0.14), ("def", plot.ACCENT2, 0.14))):
            for i, m in enumerate(order):
                r = stab[f"{s}_{m}"]
                v = r["split_half_r"] if key == "split_half" else r["yoy_r"]
                lo, hi = r["split_half_ci"] if key == "split_half" else r["yoy_ci"]
                ax.plot([lo, hi], [i + dy, i + dy], color=col, lw=2.2, alpha=0.45, solid_capstyle="butt")
                ax.plot(v, i + dy, "o", color=col, ms=6, label=SIDES[s] if i == 0 else None)
        ax.axvline(0, color=plot.SOFT, lw=0.8)
        ax.set_xlim(-0.3, 0.9); ax.set_xlabel(f"{ttl}: r, 95% interval")
        ax.grid(axis="y", visible=False)
    axes[0].set_yticks(range(len(order))); axes[0].set_yticklabels([METRICS[m] for m in order], fontsize=9)
    axes[0].invert_yaxis(); axes[1].legend(loc="lower right", fontsize=9)
    oe, ox = stab["off_non_epa"]["yoy_r"], stab["off_expl_rate"]["yoy_r"]
    title = f"Offense, year to year: explosive rate r = {ox:.2f}, other plays {oe:.2f}"
    finish_panels(fig, title, f"Team-seasons {FIRST}-{last - 1}, teams resampled for intervals; explosive = run 10+ or dropback 20+ yards", path)


def fig_value(v, path, last):
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    rows = [("Offense EPA/play", v["off_epa_share_expl"]), ("Defense EPA/play allowed", v["def_epa_share_expl"]),
            ("Net EPA/play", v["net_epa_share_expl"]), ("Point differential (share of R²)", [v["margin_share_of_explained_expl"], None, None])]
    for i, (lab, (p, lo, hi)) in enumerate(rows):
        ax.barh(i, p, color=plot.ACCENT, height=0.55)
        ax.barh(i, 1 - p, left=p, color=plot.GRID, height=0.55)
        if lo is not None:
            ax.plot([lo, hi], [i, i], color=plot.INK, lw=1.6)
        ax.text(max(p, hi or 0) + 0.02, i, f"{100 * p:.0f}% explosive plays", fontsize=8.8, color=plot.INK, ha="left", va="center")
    ax.axvline(v["share_plays_explosive"], color=plot.ACCENT2, ls="--", lw=1.2)
    ax.text(v["share_plays_explosive"] + 0.01, -0.5, f"{100 * v['share_plays_explosive']:.0f}% of plays are explosive", color=plot.ACCENT2, fontsize=8.5, va="center")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows]); ax.set_ylim(len(rows) - 0.5, -0.8); ax.set_xlim(0, 1)
    ax.set_xlabel("Share of the differences between teams carried by explosive plays (black: 95% interval)"); ax.grid(axis="y", visible=False)
    plot.finish(fig, ax, f"Explosive plays carry {100 * v['net_epa_share_expl'][0]:.0f}% of the gap in net EPA between teams",
                f"{v['team_seasons']} team-seasons {FIRST}-{last - 1}; variance shares (seasons centred), grey = the other plays", path, source=SRC)


def fig_predict(pr, ws, path):
    fig, ax = plt.subplots(figsize=(8.8, 4.6))
    items = [("Next season, offense", pr["off"]["add_expl_to_epa"]), ("Next season, defense", pr["def"]["add_expl_to_epa"]),
             ("Next season, net", pr["net"]["add_expl_to_epa"]), (f"Games 9+, offense (from games 1-{EARLY_GAMES})", ws["off"]["add_expl_to_epa"]),
             (f"Games 9+, defense (from games 1-{EARLY_GAMES})", ws["def"]["add_expl_to_epa"])]
    for i, (lab, d) in enumerate(items):
        p, lo, hi = d["delta"]
        col = plot.ACCENT if lo > 0 else (plot.ACCENT2 if hi < 0 else plot.MUTED)
        ax.plot([lo, hi], [i, i], color=col, lw=2.4, alpha=0.5); ax.plot(p, i, "o", color=col, ms=7)
        ax.text(hi + 0.005, i, f"{p:+.3f}  (R² {d['r2_base']:.3f} to {d['r2_full']:.3f})".replace("-0.000", "0.000"), va="center", fontsize=8.6)
    ax.axvline(0, color=plot.SOFT, lw=1)
    ax.set_yticks(range(len(items))); ax.set_yticklabels([x[0] for x in items]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
    lo_ = min(x[1]["delta"][1] for x in items); hi_ = max(x[1]["delta"][2] for x in items)
    ax.set_xlim(min(lo_ - 0.02, -0.05), hi_ + 0.12)
    ax.set_xlabel("Change in out-of-sample R² from adding explosive rate to EPA/play (95% interval)")
    helps = [x for x in items if x[1]["delta"][1] > 0]
    title = ("Out of sample, explosive rate adds nothing to EPA per play" if not helps else
             f"Out of sample, explosive rate adds to EPA per play in {len(helps)} of {len(items)} tests")
    plot.finish(fig, ax, title, f"Fit on seasons {FIRST}-{TRAIN_LAST}, tested on {TRAIN_LAST + 1}-2025 outcomes; intervals resample teams and refit", path, source=SRC)


def fig_current(cs, path, cur, wk):
    fig, ax = plt.subplots(figsize=(8.4, 6.4))
    x, y = 100 * cs.raw_off_expl_rate, cs.raw_off_non_epa
    ax.scatter(x, y, s=34, color=plot.ACCENT, zorder=3)
    for t, a, b in zip(cs.team, x, y):
        ax.annotate(t, (a, b), xytext=(4, 3), textcoords="offset points", fontsize=7.8, color=plot.MUTED)
    ax.axvline(x.mean(), color=plot.SOFT, lw=0.9, ls="--"); ax.axhline(y.mean(), color=plot.SOFT, lw=0.9, ls="--")
    ax.set_xlabel("Offense explosive-play rate, % of plays"); ax.set_ylabel("Offense EPA/play on non-explosive plays")
    plot.finish(fig, ax, f"{cur} offenses: explosive rate against efficiency on the other plays",
                f"Regular season through Week {wk}; dashed lines = the average team", path, source=SRC)


def main():
    plot.style(); OUT.mkdir(parents=True, exist_ok=True)
    cur = data.latest_season_available()
    last = cur                                     # the season in progress is left out of every estimate
    p = load_plays(range(FIRST, cur + 1))
    p["expl"] = flag_explosive(p.dropback, p.yards_gained)
    res = results(p)
    off, de = side_game_sums(p, "off"), side_game_sums(p, "def")
    through = int(p[p.season == cur].week.max())
    hist = p[p.season < last]
    find = {"pulled": pull_info([data.DATA_DIR / f"pbp_{cur}.parquet"]), "seasons": f"{FIRST}-{last - 1}", "current_season": cur,
            "through_week": through, "early_games": EARLY_GAMES, "n_splits": N_SPLITS, "train": f"{FIRST}-{TRAIN_LAST}", "test": f"{TRAIN_LAST + 1}-{last - 1}", "boot": B,
            "definition": {"run_yards": RUN_CUT, "dropback_yards": PASS_CUT, "text": f"a designed run of {RUN_CUT}+ yards or a dropback (pass, sack or scramble) of {PASS_CUT}+ yards"},
            "plays": int(len(hist)), "explosive_plays": int(hist.expl.sum()), "games": int(hist.game_id.nunique())}
    t_all = season_table(off, de, res)
    t = t_all[(t_all.season >= FIRST) & (t_all.season < last)].reset_index(drop=True)
    find["team_seasons"] = int(len(t))

    # (1) repeatability
    frames = {"off": metric_frames(off), "def": metric_frames(de)}
    stab = stability(frames, last)
    find["stability"] = stab
    find["repeat"] = repeat_compare(t)
    # (2) value
    find["value"] = value(t, hist)
    # (3) prediction
    find["predict"] = predict(t, last)
    find["within"] = within_season(off, de, last)
    # robustness to the cut-offs
    rob = robustness_defs(hist, res[res.season < last], last)
    find["robustness_defs"] = rob
    pd.DataFrame(rob).to_csv(OUT / "robustness_definitions.csv", index=False)
    find["robust_off_expl_below_non"] = int(sum(r["off_yoy_expl"] < r["off_yoy_non"] for r in rob))
    find["robust_def_expl_below_non"] = int(sum(r["def_yoy_expl"] < r["def_yoy_non"] for r in rob))
    find["robust_net_share_range"] = [min(r["net_epa_share_expl"] for r in rob), max(r["net_epa_share_expl"] for r in rob)]
    find["robust_off_gain_range"] = [min(r["off_oos_gain"] for r in rob), max(r["off_oos_gain"] for r in rob)]
    find["robust_def_gain_range"] = [min(r["def_oos_gain"] for r in rob), max(r["def_oos_gain"] for r in rob)]
    find["robust_off_gain_ci_above_zero"] = int(sum(r["off_oos_gain_ci"][0] > 0 for r in rob))
    # study 13's explosive numbers (2006-2025, its own definition) as a cross-check
    f13 = Path("reports/13-metric-stability-atlas/findings.json")
    if f13.exists():
        a = json.loads(f13.read_text())["atlas"]
        find["study13"] = {m: {"split_half_r": a[m]["split_half_r"], "yoy_r": a[m]["yoy_r"], "seasons": a[m]["seasons"]} for m in ("off_explosive", "def_explosive", "off_epa", "def_epa") if m in a}

    # ---- tables ----
    st = pd.DataFrame(stab.values())
    st.assign(split_half_ci=st.split_half_ci.astype(str), yoy_ci=st.yoy_ci.astype(str), k_games_ci=st.k_games_ci.astype(str)).to_csv(OUT / "repeatability.csv", index=False)
    keep = ["season", "team", "games", "margin", "off_plays", "off_epa", "off_expl_rate", "off_non_epa", "off_comp_expl", "off_comp_non",
            "def_plays", "def_epa", "def_expl_rate", "def_non_epa", "def_comp_expl", "def_comp_non", "net_epa", "net_comp_expl", "net_comp_non", "net_expl_pg"]
    t[keep].round(4).to_csv(OUT / "team_seasons.csv", index=False)
    pr = find["predict"]
    pd.DataFrame([{"side": s, "model": m, "oos_r2": pr[s][f"r2_{m}"]} for s in ("off", "def", "net") for m in ("epa", "expl", "non", "epa_expl", "non_expl")]).to_csv(OUT / "prediction.csv", index=False)
    cs = current(off, de, stab, cur)
    cs.sort_values("regressed_off_expl_rate", ascending=False).round(4).to_csv(OUT / f"teams_{cur}.csv", index=False)
    find["current_teams"] = int(len(cs))
    find["current_share_signal_expl"] = {s: round(float(cs[f"share_signal_{s}_expl_rate"].median()), 3) for s in ("off", "def")}
    find["current_share_signal_non"] = {s: round(float(cs[f"share_signal_{s}_non_epa"].median()), 3) for s in ("off", "def")}
    top = cs.sort_values("regressed_off_expl_rate", ascending=False).head(3)
    find["current_top_off_expl"] = [[r.team, round(100 * r.raw_off_expl_rate, 1), round(100 * r.regressed_off_expl_rate, 1)] for r in top.itertuples()]
    find["current_league_expl_rate"] = round(float(100 * off[off.season == cur].ex.sum() / off[off.season == cur].one.sum()), 2)

    # ---- figures ----
    fig_repeat(stab, OUT / "repeatability.png", last)
    fig_value(find["value"], OUT / "value_share.png", last)
    fig_predict(find["predict"], find["within"], OUT / "out_of_sample.png")
    fig_current(cs, OUT / f"offenses_{cur}.png", cur, through)

    pd.Series(find, dtype=object).to_json(OUT / "findings.json", indent=2, default_handler=str)
    for k_, v_ in find.items():
        if k_ != "stability":
            print(k_, v_)


if __name__ == "__main__":
    main()
