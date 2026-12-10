"""18 Separation and CPOE: how much of a quarterback's completion percentage over expected is his receivers' separation?

The question: CPOE (completion percentage over expected) is the public quarterback accuracy number. nflfastR's
version is built from play-by-play: air yards, where the throw went, down, distance and the game state. It cannot see
how open the receiver was. The NFL's Next Gen Stats (NGS) version is built from player tracking, so its expected
completion rate knows the separation between the receiver and the nearest defender. The common argument is that the
box-score CPOE credits quarterbacks for open receivers, and that the tracking version fixes it. Five tests:
  (1) At the catch point, how much does separation move completions? Receiver-games, CPOE by NGS separation.
  (2) Across quarterback-seasons, how much of box-score CPOE does the separation of his targets explain?
  (3) How far apart are box-score and tracking CPOE, and how much of box-score CPOE is the difference between the two
      expected-completion models (what tracking sees that play-by-play does not)?
  (4) Does separation follow the receiver or the quarterback? Players who change teams.
  (5) Which CPOE should a club trust? Year to year, and as a forecast of next season's EPA per dropback, fit on the
      2016-2020 seasons and tested on 2021-2024 seasons predicting 2022-2025.

Data: nflverse play-by-play 2016-2026 (nflfastR cp and cpoe, EPA), regular season, and nflverse's copy of NFL Next Gen
Stats passing and receiving tables (season and weekly rows). Separation is NGS's "average separation": the distance
in yards between the receiver and the nearest defender at the moment of the catch or the incompletion, measured from
the player-tracking chips. NGS publishes a receiver's weekly row only when he has 5+ targets that week, so the
separation of a quarterback's targets is measured on the targets that went to those receivers. The 2026 season is in
progress and is used only for the current board.
Run: python -m projects.separation_cpoe
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from nflan import data, plot
from projects.explosive_plays import boot_groups, oos_r2

OUT = Path("reports/18-separation-cpoe")
SRC = "Data: nflverse play-by-play (nflfastR CPOE) and NFL Next Gen Stats via nflverse. Chart: Dylan Fanelli"
FIRST = 2016                 # Next Gen Stats tables start in 2016
TRAIN_LAST = 2020            # forecast test: pairs that start 2016-2020 fit, pairs that start 2021+ are scored
B = 1000
SEED = 18
SEP_BINS = [0, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 99]
MIN_RECV_TARGETS = 30        # a receiver-season in the mover test (from his weekly NGS rows)
COLS = ["season", "season_type", "week", "game_id", "play_id", "posteam", "passer_player_id", "passer_player_name",
        "receiver_player_id", "receiver_player_name", "pass_attempt", "sack", "complete_pass", "cp", "cpoe", "air_yards",
        "qb_epa", "qb_dropback", "qb_spike", "two_point_attempt"]


# =====================================================================================================
# Engine (pure functions; tested on made-up data in tests/test_separation_cpoe.py)
# =====================================================================================================
def attempts(pbp: pd.DataFrame) -> pd.DataFrame:
    """Regular-season pass attempts that carry nflfastR's expected completion (cp): no sacks, spikes or two-point tries."""
    m = ((pbp.season_type == "REG") & (pbp.pass_attempt == 1) & (pbp.sack.fillna(0) == 0) & (pbp.qb_spike.fillna(0) == 0)
         & (pbp.two_point_attempt.fillna(0) == 0) & pbp.cp.notna() & pbp.cpoe.notna())
    return pbp.loc[m].copy()


def attach_separation(att: pd.DataFrame, recv_weeks: pd.DataFrame) -> pd.DataFrame:
    """Each attempt gets its target's NGS separation and cushion for that week (NaN when NGS has no weekly row)."""
    r = recv_weeks[["season", "week", "player_gsis_id", "avg_separation", "avg_cushion"]].rename(
        columns={"player_gsis_id": "receiver_player_id", "avg_separation": "sep", "avg_cushion": "cushion"})
    r = r.drop_duplicates(["season", "week", "receiver_player_id"])
    return att.merge(r, on=["season", "week", "receiver_player_id"], how="left")


def receiver_games(att: pd.DataFrame) -> pd.DataFrame:
    """One row per receiver-game with an NGS separation: targets, catches, expected catches (sum of cp) and CPOE in points."""
    m = att[att.sep.notna() & att.receiver_player_id.notna()]
    g = m.groupby(["season", "week", "receiver_player_id"]).agg(targets=("cp", "size"), catches=("complete_pass", "sum"),
                                                               exp=("cp", "sum"), sep=("sep", "first"), cushion=("cushion", "first")).reset_index()
    g["cpoe"] = 100 * (g.catches - g.exp) / g.targets
    return g


def weighted_slope(x, y, w) -> float:
    """Weighted least-squares slope of y on x."""
    x, y, w = (np.asarray(v, float) for v in (x, y, w))
    xm, ym = np.average(x, weights=w), np.average(y, weights=w)
    return float(np.sum(w * (x - xm) * (y - ym)) / np.sum(w * (x - xm) ** 2))


def bin_table(rg: pd.DataFrame, bins=SEP_BINS) -> pd.DataFrame:
    """Target-weighted CPOE (points) by separation bin."""
    b = pd.cut(rg.sep, bins, right=False)
    t = rg.groupby(b, observed=True).agg(receiver_games=("targets", "size"), targets=("targets", "sum"),
                                         catches=("catches", "sum"), exp=("exp", "sum"))
    t["cpoe"] = 100 * (t.catches - t.exp) / t.targets
    t["catch_rate"] = t.catches / t.targets
    t["exp_rate"] = t.exp / t.targets
    t.index = [f"{iv.left:g}-{iv.right:g}" if iv.right < 99 else f"{iv.left:g}+" for iv in t.index]
    return t


def qb_seasons(att: pd.DataFrame, dropbacks: pd.DataFrame, ngs_pass_season: pd.DataFrame) -> pd.DataFrame:
    """Quarterback-seasons with an NGS season row (NGS-qualified passers): box-score CPOE and expected completion from
    nflfastR, tracking CPOE and expected completion from NGS, the separation of his measured targets and its coverage,
    his team (most attempts), and EPA per dropback."""
    g = att.groupby(["season", "passer_player_id"])
    q = g.agg(name=("passer_player_name", "last"), att=("cp", "size"), cpoe=("cpoe", "mean"), xcomp=("cp", "mean"),
              sep=("sep", "mean"), cushion=("cushion", "mean"), sep_cov=("sep", lambda s: s.notna().mean()),
              air=("air_yards", "mean")).reset_index()
    q["xcomp"] = 100 * q.xcomp
    team = att.groupby(["season", "passer_player_id"]).posteam.agg(lambda s: s.value_counts().index[0]).rename("team")
    q = q.join(team, on=["season", "passer_player_id"])
    epa = dropbacks.groupby(["season", "passer_player_id"]).qb_epa.mean().rename("epa_db")
    q = q.join(epa, on=["season", "passer_player_id"])
    n = ngs_pass_season.rename(columns={"player_gsis_id": "passer_player_id", "expected_completion_percentage": "ngs_xcomp",
                                         "completion_percentage_above_expectation": "ngs_cpoe", "attempts": "ngs_att"})
    q = q.merge(n[["season", "passer_player_id", "ngs_att", "ngs_xcomp", "ngs_cpoe", "aggressiveness", "avg_time_to_throw"]],
                on=["season", "passer_player_id"], how="inner")
    q["gap"] = q.ngs_xcomp - q.xcomp      # how much easier (+) tracking says his throws were than play-by-play does
    return q


def centre(df: pd.DataFrame, cols, by: str = "season") -> pd.DataFrame:
    """Subtract each season's mean (league-wide shifts are not player signal)."""
    out = df.copy()
    for c in cols:
        out[c] = out[c] - out.groupby(by)[c].transform("mean")
    return out


def cov_share(y, part) -> float:
    """Share of var(y) that a part carries: cov(y, part) / var(y). The shares of parts that add up to y add up to 1."""
    y, part = np.asarray(y, float), np.asarray(part, float)
    return float(np.cov(y, part)[0, 1] / np.var(y, ddof=1))


def r2(x, y) -> float:
    """In-sample R^2 of y on one or more columns x (OLS with an intercept)."""
    X = np.column_stack([np.ones(len(y)), np.asarray(x, float).reshape(len(y), -1)])
    y = np.asarray(y, float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return float(1 - np.sum((y - X @ b) ** 2) / np.sum((y - y.mean()) ** 2))


def slope(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))


def next_pairs(df: pd.DataFrame, key: str, cols) -> pd.DataFrame:
    """Each player-season joined to the same player's next season (suffix _next)."""
    nx = df[["season", key] + list(cols)].assign(season=df.season - 1)
    return df.merge(nx, on=["season", key], suffixes=("", "_next"))


def corr(a, b) -> float:
    return float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])


# =====================================================================================================
# Study
# =====================================================================================================
def _r(x, d=4):
    if isinstance(x, (list, tuple)):
        return [_r(v, d) for v in x]
    return round(float(x), d)


def load(cur: int):
    p = data.load_pbp(range(FIRST, cur + 1), columns=COLS)
    rw = data.load_ngs_receiving()
    ng = data.load_ngs_passing()
    return p, rw, ng


def main():
    plot.style(); OUT.mkdir(parents=True, exist_ok=True)
    cur = data.latest_season_available()
    last = cur - 1                                   # the season in progress is left out of every estimate
    pbp, rw, ng = load(cur)
    pbp = pbp[pbp.season_type == "REG"]
    rweek = rw[(rw.week > 0) & (rw.season_type == "REG")]
    att = attach_separation(attempts(pbp), rweek)
    drop = pbp[(pbp.qb_dropback == 1) & pbp.qb_epa.notna()]
    through = int(pbp[pbp.season == cur].week.max())
    ngs_season = ng[(ng.week == 0) & (ng.season_type == "REG")]
    q_all = qb_seasons(att, drop, ngs_season)
    hist_att = att[att.season <= last]
    find = {"pulled": {f: dt.date.fromtimestamp((data.DATA_DIR / f).stat().st_mtime).isoformat()
                       for f in (f"pbp_{cur}.parquet", "ngs_receiving.parquet", "ngs_passing.parquet") if (data.DATA_DIR / f).exists()},
            "seasons": f"{FIRST}-{last}", "current_season": cur, "through_week": through, "boot": B,
            "train": f"{FIRST}-{TRAIN_LAST}", "test": f"{TRAIN_LAST + 1}-{last - 1}",
            "attempts": int(len(hist_att)), "attempts_with_sep": int(hist_att.sep.notna().sum()),
            "sep_coverage": _r(hist_att.sep.notna().mean())}

    # ---- (1) receiver-games: separation at the catch point and completions -----------------------------------------
    rg = receiver_games(hist_att)
    find["receiver_games"] = int(len(rg)); find["receiver_game_targets"] = int(rg.targets.sum())
    tb = bin_table(rg)
    tb.round(4).to_csv(OUT / "cpoe_by_separation.csv", index_label="separation_yards")
    sl = boot_groups(lambda i: weighted_slope(rg.sep.values[i], rg.cpoe.values[i], rg.targets.values[i]), len(rg),
                     rg.receiver_player_id.values, B, SEED)
    sl_exp = weighted_slope(rg.sep, 100 * rg.exp / rg.targets, rg.targets)
    find["catch_point"] = {"cpoe_per_yard": _r(sl, 3), "xcomp_per_yard": _r(sl_exp, 3),
                           "sep_mean": _r(np.average(rg.sep, weights=rg.targets), 3),
                           "sep_sd": _r(np.sqrt(np.cov(rg.sep, aweights=rg.targets)), 3),
                           "bins": {k: {"cpoe": _r(r.cpoe, 2), "targets": int(r.targets), "catch_rate": _r(r.catch_rate), "exp_rate": _r(r.exp_rate)}
                                    for k, r in tb.iterrows()},
                           "cushion_r": _r(corr(rg.dropna(subset=["cushion"]).cushion, rg.dropna(subset=["cushion"]).cpoe), 3),
                           "sep_r": _r(corr(rg.sep, rg.cpoe), 3)}

    # ---- (2) and (3) quarterback-seasons ------------------------------------------------------------------------------
    q = q_all[q_all.season <= last].reset_index(drop=True)
    qc = centre(q, ["cpoe", "ngs_cpoe", "gap", "sep", "aggressiveness", "xcomp", "ngs_xcomp", "epa_db", "cushion", "air"])
    grp = qc.passer_player_id.values
    find["qb_seasons"] = int(len(qc)); find["qbs"] = int(qc.passer_player_id.nunique())
    find["qb_att_median"] = int(qc.att.median()); find["qb_sep_cov"] = _r([qc.sep_cov.median(), qc.sep_cov.min(), qc.sep_cov.max()])
    find["sd"] = {c: _r(q.groupby("season")[c].transform(lambda s: s - s.mean()).std(), 3) for c in ("cpoe", "ngs_cpoe", "gap", "sep")}
    S = lambda cols: boot_groups(lambda i: r2(qc[cols].values[i], qc.cpoe.values[i]), len(qc), grp, B, SEED)
    find["explain"] = {"r2_sep": _r(S(["sep"])), "r2_sep_aggr": _r(S(["sep", "aggressiveness"])),
                       "r2_gap": _r(S(["gap"])),
                       "slope_sep": _r(boot_groups(lambda i: slope(qc.sep.values[i], qc.cpoe.values[i]), len(qc), grp, B, SEED), 3)}
    # held out: the separation fit on 2016-2020 seasons, scored on 2021-last
    tr, te = qc[qc.season <= TRAIN_LAST], qc[qc.season > TRAIN_LAST]
    find["explain"]["oos_r2_sep"] = _r(oos_r2(tr[["sep"]], tr.cpoe, te[["sep"]], te.cpoe))
    find["explain"]["oos_r2_sep_aggr"] = _r(oos_r2(tr[["sep", "aggressiveness"]], tr.cpoe, te[["sep", "aggressiveness"]], te.cpoe))
    find["explain"]["oos_r2_gap"] = _r(oos_r2(tr[["gap"]], tr.cpoe, te[["gap"]], te.cpoe))
    # identity: box-score CPOE = tracking CPOE + gap (up to the two sources counting slightly different attempts)
    resid = (qc.cpoe - qc.ngs_cpoe - qc.gap)
    find["identity_resid_sd"] = _r(resid.std(), 3)
    # robustness: Next Gen Stats introduced completion probability in 2018 and rebuilt it for 2025 ("CP 2.0"), so the
    # same tests on 2018-2024 only
    rb = qc[qc.season.between(2018, 2024)].reset_index(drop=True)
    find["robust_2018_2024"] = {"n": int(len(rb)), "r": _r(corr(rb.cpoe, rb.ngs_cpoe), 3), "share_gap": _r(cov_share(rb.cpoe, rb.gap), 3),
                                "r2_sep": _r(r2(rb[["sep"]].values, rb.cpoe.values)), "gap_sep_r": _r(corr(rb.gap, rb.sep), 3)}
    find["two_cpoe"] = {"r": _r(boot_groups(lambda i: corr(qc.cpoe.values[i], qc.ngs_cpoe.values[i]), len(qc), grp, B, SEED), 3),
                        "share_gap": _r(boot_groups(lambda i: cov_share(qc.cpoe.values[i], qc.gap.values[i]), len(qc), grp, B, SEED), 3),
                        "share_ngs": _r(boot_groups(lambda i: cov_share(qc.cpoe.values[i], qc.ngs_cpoe.values[i]), len(qc), grp, B, SEED), 3),
                        "gap_sep_r": _r(boot_groups(lambda i: corr(qc.gap.values[i], qc.sep.values[i]), len(qc), grp, B, SEED), 3),
                        "gap_aggr_r": _r(corr(qc.gap, qc.aggressiveness), 3), "gap_air_r": _r(corr(qc.gap, qc.air), 3),
                        "ngs_sep_r": _r(corr(qc.ngs_cpoe, qc.sep), 3), "cpoe_sep_r": _r(corr(qc.cpoe, qc.sep), 3)}

    # ---- (4) does separation follow the receiver or the quarterback? ---------------------------------------------------
    rr = rweek[rweek.season <= last].assign(sxt=lambda d: d.avg_separation * d.targets)
    rs = rr.groupby(["season", "player_gsis_id"]).agg(name=("player_display_name", "last"), pos=("player_position", "last"),
                                                     t=("targets", "sum"), sxt=("sxt", "sum"),
                                                     team=("team_abbr", lambda s: s.value_counts().index[0]),
                                                     teams=("team_abbr", "nunique")).reset_index()
    rs = rs[(rs.t >= MIN_RECV_TARGETS) & (rs.teams == 1)].assign(sep=lambda d: d.sxt / d.t)
    rs = centre(rs, ["sep"])
    rp = next_pairs(rs, "player_gsis_id", ["sep", "team"])
    mv = {}
    for lab, d in (("stayed", rp[rp.team == rp.team_next]), ("moved", rp[rp.team != rp.team_next])):
        d = d.reset_index(drop=True)
        mv[lab] = {"n": int(len(d)), "r": _r(boot_groups(lambda i: corr(d.sep.values[i], d.sep_next.values[i]), len(d), d.player_gsis_id.values, B, SEED), 3)}
    qp_all = next_pairs(qc, "passer_player_id", ["sep", "team", "cpoe", "ngs_cpoe", "gap", "epa_db", "aggressiveness"])
    qm = {}
    for lab, d in (("stayed", qp_all[qp_all.team == qp_all.team_next]), ("moved", qp_all[qp_all.team != qp_all.team_next])):
        d = d.reset_index(drop=True)
        qm[lab] = {"n": int(len(d)), "r": _r(boot_groups(lambda i: corr(d.sep.values[i], d.sep_next.values[i]), len(d), d.passer_player_id.values, B, SEED), 3)}
    find["follow"] = {"receivers": mv, "qbs": qm, "min_receiver_targets": MIN_RECV_TARGETS}
    pd.DataFrame([dict(group=f"{w} ({k})", n=v["n"], r=v["r"][0], lo=v["r"][1], hi=v["r"][2])
                  for w, dd in (("receivers", mv), ("quarterbacks' targets", qm)) for k, v in dd.items()]).to_csv(OUT / "separation_follows.csv", index=False)

    # ---- (5) which CPOE to trust -----------------------------------------------------------------------------------
    # separation-adjusted box-score CPOE: remove the part the target's separation explains (slope fit on the train seasons)
    b_sep = slope(tr.sep, tr.cpoe)
    qc["cpoe_adj"] = qc.cpoe - b_sep * qc.sep
    find["adj_slope_train"] = _r(b_sep, 3)
    qp = next_pairs(qc, "passer_player_id", ["cpoe", "ngs_cpoe", "cpoe_adj", "gap", "sep", "epa_db"]).reset_index(drop=True)
    gq = qp.passer_player_id.values
    find["pairs"] = int(len(qp))
    LAB = {"cpoe": "Box-score CPOE (nflfastR)", "ngs_cpoe": "Tracking CPOE (Next Gen Stats)", "cpoe_adj": "Box-score CPOE, separation removed",
           "gap": "Tracking minus box-score expected completion", "sep": "Separation of his targets", "epa_db": "EPA per dropback"}
    yo = {}
    for c in LAB:
        yo[c] = {"yoy": _r(boot_groups(lambda i: corr(qp[c].values[i], qp[c + "_next"].values[i]), len(qp), gq, B, SEED), 3),
                 "next_epa": _r(boot_groups(lambda i: corr(qp[c].values[i], qp.epa_db_next.values[i]), len(qp), gq, B, SEED), 3)}
    find["repeat"] = yo
    find["yoy_diff_ngs_minus_box"] = _r(boot_groups(lambda i: corr(qp.ngs_cpoe.values[i], qp.ngs_cpoe_next.values[i]) - corr(qp.cpoe.values[i], qp.cpoe_next.values[i]),
                                                    len(qp), gq, B, SEED), 3)
    ptr, pte = qp[qp.season <= TRAIN_LAST].reset_index(drop=True), qp[qp.season > TRAIN_LAST].reset_index(drop=True)
    fc = {}
    for nm, xs in (("epa", ["epa_db"]), ("cpoe", ["cpoe"]), ("ngs_cpoe", ["ngs_cpoe"]), ("cpoe_adj", ["cpoe_adj"]),
                   ("epa_cpoe", ["epa_db", "cpoe"]), ("epa_ngs_cpoe", ["epa_db", "ngs_cpoe"]), ("epa_cpoe_sep", ["epa_db", "cpoe", "sep"]),
                   ("epa_cpoe_gap", ["epa_db", "cpoe", "gap"])):
        fc[nm] = _r(oos_r2(ptr[xs], ptr.epa_db_next, pte[xs], pte.epa_db_next))
    rng = np.random.default_rng(SEED)
    mtr = pd.Series(np.arange(len(ptr))).groupby(ptr.passer_player_id.values).apply(lambda s: s.to_numpy()).tolist()
    mte = pd.Series(np.arange(len(pte))).groupby(pte.passer_player_id.values).apply(lambda s: s.to_numpy()).tolist()
    dd = {"ngs_minus_box": [], "epa_ngs_minus_epa_cpoe": [], "epa_cpoe_minus_epa": [], "sep_added": []}
    for _ in range(B):
        i = np.concatenate([mtr[j] for j in rng.integers(0, len(mtr), len(mtr))])
        k = np.concatenate([mte[j] for j in rng.integers(0, len(mte), len(mte))])
        a, c = ptr.iloc[i], pte.iloc[k]
        o = lambda xs: oos_r2(a[xs], a.epa_db_next, c[xs], c.epa_db_next)
        dd["ngs_minus_box"].append(o(["ngs_cpoe"]) - o(["cpoe"]))
        dd["epa_ngs_minus_epa_cpoe"].append(o(["epa_db", "ngs_cpoe"]) - o(["epa_db", "cpoe"]))
        dd["epa_cpoe_minus_epa"].append(o(["epa_db", "cpoe"]) - o(["epa_db"]))
        dd["sep_added"].append(o(["epa_db", "cpoe", "sep"]) - o(["epa_db", "cpoe"]))
    pt = {"ngs_minus_box": fc["ngs_cpoe"] - fc["cpoe"], "epa_ngs_minus_epa_cpoe": fc["epa_ngs_cpoe"] - fc["epa_cpoe"],
          "epa_cpoe_minus_epa": fc["epa_cpoe"] - fc["epa"], "sep_added": fc["epa_cpoe_sep"] - fc["epa_cpoe"]}
    find["forecast"] = {"r2": fc, "train_pairs": int(len(ptr)), "test_pairs": int(len(pte)),
                        "diff": {k: _r([pt[k], *np.percentile(v, [2.5, 97.5])]) for k, v in dd.items()}}

    # ---- current boards ------------------------------------------------------------------------------------------
    boards = {}
    for s in (last, cur):
        b = q_all[q_all.season == s].copy()
        b = centre(b, ["sep", "gap"]).rename(columns={"sep": "sep_vs_league", "gap": "gap_vs_league"})
        b["sep_part"] = b_sep * b.sep_vs_league          # CPOE points his targets' separation accounts for
        b = b.sort_values("cpoe", ascending=False)
        cols = ["name", "team", "att", "cpoe", "ngs_cpoe", "gap_vs_league", "sep_vs_league", "sep_part", "sep_cov", "aggressiveness"]
        b[cols].round(3).to_csv(OUT / f"qb_board_{s}.csv", index=False)
        top_gap = b.sort_values("gap_vs_league", ascending=False)
        boards[str(s)] = {"n": int(len(b)),
                          "most_helped": [[r["name"], r.team, _r(r.gap_vs_league, 2), _r(r.cpoe, 2), _r(r.ngs_cpoe, 2), _r(r.sep_vs_league, 2)] for _, r in top_gap.head(3).iterrows()],
                          "least_helped": [[r["name"], r.team, _r(r.gap_vs_league, 2), _r(r.cpoe, 2), _r(r.ngs_cpoe, 2), _r(r.sep_vs_league, 2)] for _, r in top_gap.tail(3).iloc[::-1].iterrows()],
                          "max_abs_sep_part": _r(b.sep_part.abs().max(), 2),
                          "rank_r": _r(b.cpoe.rank().corr(b.ngs_cpoe.rank()), 3)}
    find["boards"] = boards

    # ---- figures ---------------------------------------------------------------------------------------------------
    figures(find, tb, qc, b_sep, last, cur)
    import json
    (OUT / "findings.json").write_text(json.dumps(find, indent=1, default=float))
    for k, v in find.items():
        print(k, v)


def figures(f, tb, qc, b_sep, last, cur):
    # 1. hero: the two CPOEs, latest full season, with names
    b = pd.read_csv(OUT / f"qb_board_{last}.csv")
    fig, ax = plt.subplots(figsize=(9, 6))
    lim = [min(b.cpoe.min(), b.ngs_cpoe.min()) - 1, max(b.cpoe.max(), b.ngs_cpoe.max()) + 1]
    ax.plot(lim, lim, color=plot.SOFT, lw=1, ls="--")
    ax.scatter(b.cpoe, b.ngs_cpoe, s=28, color=plot.ACCENT, zorder=3)
    lab = pd.concat([b.nlargest(4, "gap_vs_league"), b.nsmallest(4, "gap_vs_league"), b.nlargest(3, "cpoe"), b.nsmallest(2, "cpoe")]).drop_duplicates("name")
    for _, r in lab.iterrows():
        ax.annotate(r["name"], (r.cpoe, r.ngs_cpoe), xytext=(4, 3), textcoords="offset points", fontsize=8, color=plot.INK)
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Box-score CPOE, nflfastR (points)"); ax.set_ylabel("Tracking CPOE, Next Gen Stats (points)")
    ax.text(0.98, 0.04, "Below the line: play-by-play credits him with more\nthan tracking does (his throws were easier than they look)",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color=plot.MUTED)
    plot.finish(fig, ax, f"Box-score and tracking CPOE mostly agree (r = {f['two_cpoe']['r'][0]:.2f}, {f['seasons']})",
                f"Dots: {last} qualified passers. r over all {f['qb_seasons']} quarterback-seasons. Dashed line: equal CPOE on both.", OUT / "two_cpoe.png", SRC)

    # 2. receiver-games: CPOE by separation at the catch point
    fig, ax = plt.subplots()
    x = np.arange(len(tb))
    ax.bar(x, tb.cpoe, color=[plot.ACCENT if v >= 0 else plot.ACCENT2 for v in tb.cpoe], width=0.7)
    for i, (v, n) in enumerate(zip(tb.cpoe, tb.targets)):
        ax.text(i, v + (0.4 if v >= 0 else -0.4), f"{v:+.1f}\n{n:,} tgts", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.5, color=plot.MUTED)
    ax.axhline(0, color=plot.INK, lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels(tb.index)
    ax.set_xlabel("Receiver's average separation at the catch point that game (yards)"); ax.set_ylabel("Catch rate over nflfastR expected (points)")
    ax.margins(y=0.18)
    plot.finish(fig, ax, f"Each yard of separation adds {f['catch_point']['cpoe_per_yard'][0]:.1f} points of CPOE",
                f"{f['receiver_games']:,} receiver-games with 5+ targets, {f['seasons']}. nflfastR's model cannot see separation.", OUT / "cpoe_by_separation.png", SRC)

    # 3. which number to trust: year to year and next-season EPA, with intervals
    order = ["cpoe", "ngs_cpoe", "cpoe_adj", "gap", "sep"]
    labs = ["Box-score CPOE", "Tracking CPOE", "Box-score CPOE,\nseparation removed", "Tracking minus\nbox-score xComp", "Separation of\nhis targets"]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    y = np.arange(len(order))
    for off, key, col, lab in ((-0.18, "yoy", plot.ACCENT, "Same number next season (year-to-year r)"), (0.18, "next_epa", plot.ACCENT2, "Next season's EPA per dropback (r)")):
        v = np.array([f["repeat"][c][key] for c in order])
        ax.barh(y + off, v[:, 0], height=0.34, color=col, label=lab)
        ax.errorbar(v[:, 0], y + off, xerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt="none", ecolor=plot.INK, lw=0.9, capsize=2)
    ax.set_yticks(y); ax.set_yticklabels(labs); ax.invert_yaxis(); ax.axvline(0, color=plot.INK, lw=0.8)
    ax.set_xlabel("Correlation across consecutive quarterback-seasons (95% interval, resampling quarterbacks)")
    ax.legend(loc="lower right", fontsize=8)
    plot.finish(fig, ax, "Tracking CPOE repeats like box-score CPOE and forecasts no better",
                f"{f['pairs']} consecutive seasons by the same quarterback, {f['seasons']}.", OUT / "which_cpoe.png", SRC)

    # 4. separation follows the receiver
    s = pd.read_csv(OUT / "separation_follows.csv")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    y = np.arange(len(s))
    ax.barh(y, s.r, color=[plot.ACCENT if "receivers" in g else plot.ACCENT2 for g in s.group], height=0.55)
    ax.errorbar(s.r, y, xerr=[s.r - s.lo, s.hi - s.r], fmt="none", ecolor=plot.INK, lw=0.9, capsize=3)
    ax.set_yticks(y); ax.set_yticklabels([f"{g}, n = {n}" for g, n in zip(s.group, s.n)]); ax.invert_yaxis()
    ax.axvline(0, color=plot.INK, lw=0.8); ax.set_xlabel("Year-to-year r of separation (95% interval)")
    plot.finish(fig, ax, "Separation travels with the receiver more than with the passer",
                f"Players who changed teams between seasons against those who stayed, {f['seasons']}.", OUT / "separation_follows.png", SRC)


if __name__ == "__main__":
    main()
