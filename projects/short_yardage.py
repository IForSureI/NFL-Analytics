"""17 Short Yardage: what is a quarterback sneak worth?

The Eagles made the quarterback push sneak (the "tush push") famous. This study asks four things:
  1. On 3rd and 4th down with 1 or 2 yards to go, how often does a quarterback sneak convert, against other runs and
     passes, holding distance, field position (goal line included), down, the pregame spread and season fixed?
  2. How the league and the Eagles used it over time, and whether the Eagles' sneak beats other teams' sneaks by more
     than chance (game bootstrap, permutation test, team heterogeneity and year-to-year stability).
  3. What the edge is worth in expected points (nflfastR's EP model) and win probability (the win-probability model and
     fourth-down bot of study 02, rebuilt here with the same code and settings), per game and per season, and how a
     near-automatic sneak moves the fourth-down go/kick line.
  4. The rule status, from news checked on the date in RULE_STATUS.
Hypothesis stated before the results: the sneak converts more often than any other short-yardage play once the
situation is held fixed, and the Eagles' version is a repeatable edge worth a meaningful share of a win a season.

Definition. A QB sneak is a 3rd- or 4th-down play with 1-2 yards to go where a quarterback (nflverse players table,
position QB) carries on a designed run (play_type run, not a scramble), from under center (shotgun = 0), charted up
the middle or through a guard gap. Runs he takes outside the guards, from shotgun, or as a scramble are not sneaks.
Play-by-play has no formation or push flag, so a sneak with a push and one without look the same here.
Run: python -m projects.short_yardage
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats as sps

from nflan import data, plot
from nflan.fourth import FourthDownBot, fg_range, _flip, _tick, PLAY_SECONDS
from nflan.stats import wilson, boot_r, shrink_rate
from nflan.wp import WPModel, training_frame, add_features, PBP_COLUMNS, FEATURES

OUT = Path("reports/17-short-yardage")
TEAM = "PHI"
FIRST = 2018                    # the study window
PUSH_FROM = 2022                # the Eagles' push-sneak era (the first season they ran it as a staple)
FIRST_MODERN = 2016             # study 02's component-model window
LAST = data.latest_season_available()
N_BOOT = 300
N_PERM = 5000
SEED = 17
KINDS = ["sneak", "qb_run", "run", "pass"]
KIND_LABEL = {"sneak": "QB sneak", "qb_run": "Other QB designed run", "run": "Non-QB run", "pass": "Pass (incl. sacks, scrambles)"}
FP_EDGES = [0, 2, 10, 50, 99]
FP_LABELS = ["goal line (1-2)", "3-10", "11-50", "own half (51-99)"]
# Checked against news on 2026-12-08 (see the README for the sources).
RULE_STATUS = {
    "checked": "2026-12-08",
    "status_2025": "legal: the Packers' proposal to ban pushing or pulling the runner failed at the owners' meeting in Minneapolis on May 21, 2025",
    "vote_2025_for": 22, "vote_2025_against": 10, "votes_needed": 24,
    "status_2026": "legal: no team submitted a proposal to ban or change it before the 2026 rule-proposal deadline, and it was not on the agenda of the annual meeting in March 2026",
    "sources": [
        ["Associated Press via ABC7, 'NFL receives no tush push ban proposal this year after effort last year to ban it failed'", "2026-02-25",
         "https://abc7.com/post/nfl-receives-no-tush-push-ban-proposal-year-effort-last-failed/18649378/"],
        ["Fox Sports, '2026 NFL Rule Changes: Tush Push to Stay; 5 Proposals to be Voted on'", "2026-03-25",
         "https://www.foxsports.com/stories/nfl/2026-nfl-rule-changes-tush-push-stay-5-proposals-voted"],
        ["NPR, 'The tush push lives on. NFL teams vote to keep the controversial play'", "2025-05-21",
         "https://www.npr.org/2025/05/21/nx-s1-5406206/nfl-tush-push-ban-owners-vote-football"],
    ],
}
NEWS = {"checked": "2026-12-08",
        "phi_qb": "Jalen Hurts went on injured reserve on Oct. 17, 2026 with blood clots and is out for the season; the Eagles started Tanner McKee in Weeks 6-8 and Joe Milton from Week 9"}
EXTRA = ["play_id", "week", "yards_gained", "touchdown", "td_team", "field_goal_attempt", "field_goal_result", "kick_distance",
         "roof", "punt_attempt", "desc", "penalty", "qb_kneel", "qb_spike", "qb_scramble", "shotgun", "run_location", "run_gap",
         "rusher_player_id", "rusher_player_name", "aborted_play", "ep", "epa", "fumble_lost"]
COLS = sorted(set(PBP_COLUMNS + EXTRA))


# ---------------------------------------------------------------------------------------------------------------------
# definitions (tested on made-up plays in tests/test_short_yardage.py)
# ---------------------------------------------------------------------------------------------------------------------
def classify(d: pd.DataFrame, qb_ids) -> pd.Series:
    """'sneak', 'qb_run', 'run' or 'pass' for each run or pass play. Scrambles and sacks are passes (the call was a pass)."""
    qb = d["rusher_player_id"].isin(set(qb_ids))
    scr = d["qb_scramble"].fillna(0).eq(1)
    run = d["play_type"].eq("run") & ~scr
    under = d["shotgun"].fillna(0).eq(0)
    inside = d["run_location"].eq("middle") | d["run_gap"].eq("guard")
    sneak = run & qb & under & inside & d["ydstogo"].le(2)
    return pd.Series(np.select([sneak, run & qb, run], ["sneak", "qb_run", "run"], "pass"), index=d.index)


def converted(d: pd.DataFrame) -> pd.Series:
    """Gained the distance or scored a touchdown for the offense: the same rule as study 02's conversion model."""
    return ((d["yards_gained"] >= d["ydstogo"]) | (d["touchdown"].eq(1) & d["td_team"].eq(d["posteam"]))).astype(int)


def fp_bucket(yardline_100) -> pd.Series:
    return pd.cut(pd.Series(yardline_100), FP_EDGES, labels=FP_LABELS).astype(str)


def short_yardage(pbp: pd.DataFrame, qb_ids, max_togo: int = 2) -> pd.DataFrame:
    """3rd and 4th downs with 1 to max_togo yards to go, runs and passes, kneels and spikes out, with kind and conversion."""
    d = pbp[pbp["down"].isin([3, 4]) & pbp["ydstogo"].between(1, max_togo) & pbp["play_type"].isin(["run", "pass"])
            & pbp["qb_kneel"].fillna(0).ne(1) & pbp["qb_spike"].fillna(0).ne(1)].copy()
    d["kind"] = classify(d, qb_ids)
    d["conv"] = converted(d)
    d["fp"] = fp_bucket(d["yardline_100"].values).values
    d["is4"] = d["down"].eq(4).astype(int)
    d["dist"] = d["ydstogo"].astype(int)
    return d


def breakeven(wp_conv, wp_fail, wp_kick):
    """The conversion chance at which going equals the best kick: p* = (kick - fail) / (convert - fail), clipped to [0, 1]."""
    wp_conv, wp_fail, wp_kick = (np.asarray(x, float) for x in (wp_conv, wp_fail, wp_kick))
    return np.clip((wp_kick - wp_fail) / (wp_conv - wp_fail), 0, 1)


def deepest_go(yardline_100, p_star, p):
    """The deepest spot (largest yards from the opponent's end zone) where a conversion chance p clears the break-even;
    None when it clears it nowhere."""
    y = np.asarray(yardline_100); ok = np.asarray(p, float) >= np.asarray(p_star, float)
    return int(y[ok].max()) if ok.any() else None


def go_spots(p_star, p):
    """How many yard lines a conversion chance p clears the break-even at. The win-probability line is jagged, so its deepest
    clear spot can have no-go spots in front of it; the count does not hide them."""
    return int((np.asarray(p, float) >= np.asarray(p_star, float)).sum())


def ep_breakeven(ep1, yardline_100, extra, opp_start_after_punt, p_make, kickoff_start):
    """Break-even conversion chance on expected points. ep1: EP of a 1st-and-10 (or goal to go) by yardline_100 (1-99).
    Convert: EP of a first down past the sticks (a touchdown, 7 minus the opponent's EP after the kickoff, when it
    reaches the end zone). Fail: minus the opponent's EP at the spot. Field goal: make for 3 minus the opponent's EP after
    the kickoff, miss gives them the spot of the kick or the 20. Punt (from the 35 back): minus the opponent's EP at their
    expected start."""
    E = lambda yl: np.interp(np.asarray(yl, float), np.asarray(ep1.index, float), np.asarray(ep1.values, float))
    y = np.asarray(yardline_100, float)
    new = y - 1 - extra
    conv = np.where(new <= 0, 7 - E(kickoff_start), E(np.clip(new, 1, 99)))
    fail = -E(100 - y)
    pm = np.asarray(p_make, float)
    fg = np.where(pm > 0, pm * (3 - E(kickoff_start)) + (1 - pm) * -E(100 - np.maximum(y + 7, 20)), np.nan)
    punt = np.where(y >= 35, -E(np.asarray(opp_start_after_punt, float)), np.nan)
    kick = np.fmax(fg, punt)
    return breakeven(conv, fail, kick)


def perm_test(conv, is_team, strata, n=N_PERM, seed=SEED):
    """Two-sided permutation p-value for the team's rate minus everyone else's, shuffling team labels within strata
    (season x distance), so the test holds the mix of seasons and distances fixed."""
    conv = np.asarray(conv, float); is_team = np.asarray(is_team, bool); strata = np.asarray(strata)
    rng = np.random.default_rng(seed)
    obs = conv[is_team].mean() - conv[~is_team].mean()
    groups = [np.where(strata == s)[0] for s in np.unique(strata)]
    lab = is_team.copy(); hits = 0
    for _ in range(n):
        for g in groups:
            lab[g] = rng.permutation(is_team[g])
        hits += abs(conv[lab].mean() - conv[~lab].mean()) >= abs(obs) - 1e-12
    return float(obs), float((hits + 1) / (n + 1))


def game_boot(df: pd.DataFrame, fn, n=N_BOOT, seed=SEED):
    """Percentile 95% interval of fn(resampled df), resampling whole games."""
    rng = np.random.default_rng(seed)
    idx = df.groupby("game_id").indices; keys = list(idx)
    vals = []
    for _ in range(n):
        take = np.concatenate([idx[k] for k in rng.choice(keys, len(keys))])
        vals.append(fn(df.iloc[take]))
    return np.nanpercentile(np.asarray(vals, float), [2.5, 97.5], axis=0)


# ---------------------------------------------------------------------------------------------------------------------
# models
# ---------------------------------------------------------------------------------------------------------------------
FORMULA = "conv ~ C(kind, Treatment('run')) + C(dist) + C(fp) + C(season) + is4 + posteam_spread"   # for models.txt


def design(d: pd.DataFrame, group: str = "kind", levels=KINDS, base="run", controls=("dist", "fp", "season", "is4")):
    """Numpy design for the conversion logit: intercept, dummies for `group` (base level left out), then the controls
    (distance, field position and season as dummies, 4th down, pregame spread). Returns X and the column of each level."""
    cols = [np.ones(len(d))]
    where = {}
    for lv in levels:
        if lv == base:
            continue
        where[lv] = len(cols); cols.append(d[group].eq(lv).to_numpy(float))
    for c in controls:
        if c == "is4":
            cols.append(d["is4"].to_numpy(float)); continue
        vals = sorted(d[c].unique())
        for v in vals[1:]:
            cols.append(d[c].eq(v).to_numpy(float))
    cols.append(d["posteam_spread"].to_numpy(float))
    X = np.column_stack(cols)
    keep = X.std(axis=0) > 0
    keep[0] = True
    for lv, j in where.items():
        keep[j] = True
    return X[:, keep], {lv: int(keep[:j].sum()) for lv, j in where.items()}


def _logit(X, y):
    import statsmodels.api as sm
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            return sm.Logit(y, X).fit(disp=0, method="newton", maxiter=50).params
        except Exception:      # a resample with perfect separation: fall back to a lightly penalized fit
            return sm.Logit(y, X).fit_regularized(disp=0, alpha=1e-4).params


def standardized(X, y, where, levels, base):
    """Fit the logit once and return the mean predicted rate with every play set to each level (standardization)."""
    b = _logit(X, y)
    out = {}
    for lv in levels:
        Z = X.copy()
        for l2, j in where.items():
            Z[:, j] = 1.0 if l2 == lv else 0.0
        out[lv] = float(np.mean(1 / (1 + np.exp(-Z @ b))))
    return out


def adjusted_rates(d: pd.DataFrame, kinds=KINDS, controls=("dist", "fp", "season", "is4")):
    """Logit of conversion on play kind with the controls; standardized rates (every play in d scored as each kind)."""
    d = d[d["kind"].isin(kinds)]
    X, where = design(d, "kind", kinds, "run", controls)
    return standardized(X, d["conv"].to_numpy(float), where, kinds, "run")


def team_adjusted(s: pd.DataFrame, team=TEAM):
    """Among sneaks: the team's standardized rate minus everyone else's, with distance, field position, down, spread and
    season held fixed."""
    s = s.assign(grp=np.where(s["posteam"].eq(team), "team", "other"))
    X, where = design(s, "grp", ["team", "other"], "other")
    r = standardized(X, s["conv"].to_numpy(float), where, ["team", "other"], "other")
    return r["team"] - r["other"]


def game_boot_X(X, y, games, fn, n=N_BOOT, seed=SEED):
    """Game bootstrap on a prebuilt design: fn(X_rows, y_rows) for each resample of whole games; 95% percentile interval."""
    rng = np.random.default_rng(seed)
    idx = pd.Series(np.arange(len(y))).groupby(np.asarray(games)).apply(lambda q: q.to_numpy()).tolist()
    vals = []
    for _ in range(n):
        take = np.concatenate([idx[k] for k in rng.integers(0, len(idx), len(idx))])
        vals.append(fn(X[take], y[take]))
    return np.nanpercentile(np.asarray(vals, float), [2.5, 97.5], axis=0)


def edge_ci(d: pd.DataFrame, kinds=("sneak", "run"), controls=("dist", "fp", "season", "is4"), n=N_BOOT):
    """Standardized sneak-minus-run edge in d with a game-bootstrap 95% interval. The design is built once on the full
    sample; a resample keeps its columns (a dummy that is all zero in a resample has no effect on the predictions)."""
    d = d[d["kind"].isin(kinds)].reset_index(drop=True)
    X, where = design(d, "kind", list(kinds), "run", controls)
    y = d["conv"].to_numpy(float)
    f = lambda Xb, yb: (lambda r: r["sneak"] - r["run"])(standardized(Xb, yb, where, list(kinds), "run"))
    c = game_boot_X(X, y, d["game_id"], f, n=n)
    return f(X, y), float(c[0]), float(c[1])


# ---------------------------------------------------------------------------------------------------------------------
def main():
    plot.style(); OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    pbp = data.load_pbp(range(2006, LAST + 1), columns=COLS)
    players = data.load_players()
    qb_ids = players.loc[players["position"].eq("QB"), "gsis_id"].dropna().unique()
    find = {"seasons": f"{FIRST}-{LAST}", "current_season": int(LAST), "team": TEAM, "push_from": PUSH_FROM,
            "current_through_week": int(pbp[(pbp.season == LAST) & (pbp.season_type == "REG")].week.max()),
            "rule_status": RULE_STATUS, "news": NEWS, "n_boot": N_BOOT, "n_perm": N_PERM}

    # ---- the study's short-yardage plays -------------------------------------------------------------------------
    win = add_features(pbp[(pbp.season >= FIRST) & (pbp.qtr <= 5)])
    sy = short_yardage(win, qb_ids).dropna(subset=["posteam_spread"])
    sy = sy[sy.posteam.notna()].reset_index(drop=True)
    sy["phi"] = sy.posteam.eq(TEAM)
    find["n_plays"] = int(len(sy)); find["n_games"] = int(sy.game_id.nunique())
    find["n_by_kind"] = {k: int((sy.kind == k).sum()) for k in KINDS}

    # ---- definition check -----------------------------------------------------------------------------------------
    qbr = win[win.down.isin([3, 4]) & win.ydstogo.between(1, 2) & win.play_type.eq("run") & win.rusher_player_id.isin(set(qb_ids))
              & win.qb_scramble.fillna(0).ne(1) & win.qb_kneel.fillna(0).ne(1)]
    under = qbr.shotgun.fillna(0).eq(0)
    sn = sy[sy.kind == "sneak"]
    chk = {
        "sneaks": int(len(sn)),
        "middle": int(sn.run_location.eq("middle").sum()), "guard_gap": int(sn.run_gap.eq("guard").sum()),
        "sneaks_gaining_5plus": int((sn.yards_gained >= 5).sum()),
        "under_center_qb_runs_outside_guards": int((under & qbr.run_location.isin(["left", "right"]) & ~qbr.run_gap.eq("guard")).sum()),
        "outside_runs_gaining_5plus_share": round(float((qbr[under & qbr.run_location.isin(["left", "right"]) & ~qbr.run_gap.eq("guard")].yards_gained >= 5).mean()), 3),
        "under_center_qb_runs_no_location": int((under & qbr.run_location.isna()).sum()),
        "no_location_converted": round(float(converted(qbr[under & qbr.run_location.isna()]).mean()), 3),
        "shotgun_qb_inside_runs": int((~under & (qbr.run_location.eq("middle") | qbr.run_gap.eq("guard"))).sum()),
        "desc_says_sneak": int(sn.desc.str.contains("sneak", case=False, na=False).sum()),
        "desc_says_sneak_last": int(win[win.desc.str.contains("sneak", case=False, na=False)].season.max()),
    }
    chk["share_5plus"] = round(chk["sneaks_gaining_5plus"] / chk["sneaks"], 4)
    find["definition_check"] = chk
    chk["sample_counted"], chk["sample_excluded"] = 30, 15
    samp = pd.concat([sn.sample(chk["sample_counted"], random_state=SEED).assign(group="counted as sneak"),
                      qbr[under & classify(qbr, qb_ids).ne("sneak")].sample(chk["sample_excluded"], random_state=SEED).assign(group="under-center QB run, not counted")])
    samp[["group", "season", "week", "posteam", "down", "ydstogo", "yardline_100", "shotgun", "run_location", "run_gap", "yards_gained", "desc"]].to_csv(OUT / "sneak_definition_sample.csv", index=False)

    # ---- 1. conversion by play type ---------------------------------------------------------------------------------
    raw = []
    for k in KINDS:
        for dist in (1, 2):
            g = sy[(sy.kind == k) & (sy.dist == dist)]
            lo, hi = wilson(g.conv.sum(), len(g))
            raw.append(dict(kind=k, dist=dist, n=len(g), rate=g.conv.mean(), lo=lo, hi=hi))
    raw = pd.DataFrame(raw)
    raw.round(4).to_csv(OUT / "conversion_by_play_type.csv", index=False)
    find["raw"] = {f"{r.kind}_{r.dist}": [round(r.rate, 4), round(r.lo, 4), round(r.hi, 4), int(r.n)] for r in raw.itertuples()}
    with open(OUT / "models.txt", "w") as fh:
        fh.write("Conversion on 3rd/4th and 1-2 yards to go, logit, errors clustered by game\n")
        mc = smf.logit(FORMULA, data=sy).fit(disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(sy.game_id)[0]})
        fh.write(str(mc.summary()) + "\n\n")

    X, where = design(sy, "kind", KINDS, "run")
    yv = sy["conv"].to_numpy(float)
    def adj_fn(Xb, yb):
        a = standardized(Xb, yb, where, KINDS, "run")
        return [a[k] for k in KINDS] + [a["sneak"] - a["run"], a["sneak"] - a["pass"], a["sneak"] - a["qb_run"]]
    ci = game_boot_X(X, yv, sy.game_id, adj_fn, n=N_BOOT)
    point = adj_fn(X, yv)
    find["adjusted"] = {k: [round(point[i], 4), round(ci[0, i], 4), round(ci[1, i], 4)] for i, k in enumerate(KINDS)}
    find["sneak_minus_run"] = [round(point[4], 4), round(ci[0, 4], 4), round(ci[1, 4], 4)]
    find["sneak_minus_pass"] = [round(point[5], 4), round(ci[0, 5], 4), round(ci[1, 5], 4)]
    find["sneak_minus_qb_run"] = [round(point[6], 4), round(ci[0, 6], 4), round(ci[1, 6], 4)]
    # by distance, at the goal line and by down: standardized within each slice
    sl = {}
    for name, mask, ctrl in (("1_yard", sy.dist == 1, ("fp", "season", "is4")), ("2_yards", sy.dist == 2, ("fp", "season", "is4")),
                             ("goal_line", sy.fp == FP_LABELS[0], ("dist", "season", "is4")),
                             ("4th_down", sy.down == 4, ("dist", "fp", "season")), ("3rd_down", sy.down == 3, ("dist", "fp", "season"))):
        g = sy[mask].reset_index(drop=True)
        r = adjusted_rates(g, KINDS, ctrl)
        e = edge_ci(g, controls=ctrl, n=150)
        sl[name] = {"n": int(len(g)), "n_sneak": int((g.kind == "sneak").sum()), "rates": {k: round(v, 4) for k, v in r.items()},
                    "sneak_minus_run": [round(e[0], 4), round(e[1], 4), round(e[2], 4)]}
    find["slices"] = sl
    # robustness of the sneak-minus-run edge
    rob = []
    noloc = qbr[under & qbr.run_location.isna() & qbr.season.ge(FIRST)].index
    variants = [
        ("all plays (main)", sy),
        ("Eagles left out", sy[~sy.phi]),
        (f"{PUSH_FROM}-{LAST} only", sy[sy.season >= PUSH_FROM]),
        (f"{FIRST}-{PUSH_FROM - 1} only", sy[sy.season < PUSH_FROM]),
        ("strict: charted up the middle only", sy[~((sy.kind == "sneak") & ~sy.run_location.eq("middle"))]),
        ("goal line left out", sy[sy.fp != FP_LABELS[0]]),
        ("penalty plays left out", sy[sy.penalty.fillna(0).eq(0)]),
        ("regular season only", sy[sy.season_type.eq("REG")]),
    ]
    # under-center QB runs with no charted location (mostly fumbled or aborted snaps) counted as failed sneaks
    ab = short_yardage(win.loc[win.index.isin(noloc)], qb_ids).dropna(subset=["posteam_spread"]).assign(kind="sneak", phi=lambda x: x.posteam.eq(TEAM))
    variants.append(("botched under-center QB plays counted as sneaks", pd.concat([sy, ab], ignore_index=True)))
    for name, g in variants:
        e = edge_ci(g.reset_index(drop=True), n=100)
        rob.append(dict(version=name, n=int(g.kind.isin(["sneak", "run"]).sum()), n_sneak=int((g.kind == "sneak").sum()),
                        edge=round(e[0], 4), lo=round(e[1], 4), hi=round(e[2], 4)))
    pd.DataFrame(rob).to_csv(OUT / "robustness_sneak_edge.csv", index=False)
    find["robustness"] = rob

    # hero figure: raw and adjusted rates by kind
    fig, ax = plt.subplots(figsize=(9, 5.2))
    y = np.arange(len(KINDS))[::-1]
    for i, (dist, col, off) in enumerate(((1, plot.ACCENT, 0.17), (2, plot.ACCENT2, -0.17))):
        r = raw[raw.dist == dist].set_index("kind").loc[KINDS]
        ax.errorbar(100 * r.rate, y + off, xerr=[100 * (r.rate - r.lo), 100 * (r.hi - r.rate)], fmt="o", color=col, ecolor=col, lw=1.4, ms=7, label=f"{dist} yard{'s' if dist == 2 else ''} to go")
        for yy, rr in zip(y + off, r.itertuples()):
            ax.annotate(f"{100 * rr.rate:.0f}%  (n={rr.n:,})", (100 * rr.hi, yy), textcoords="offset points", xytext=(6, -3), fontsize=8.5, color=plot.MUTED)
    ax.set_yticks(y); ax.set_yticklabels([KIND_LABEL[k] for k in KINDS]); ax.set_xlim(20, 100)
    ax.set_xlabel("Converted (%)"); ax.grid(axis="y", visible=False); ax.legend(loc="lower left", fontsize=9)
    a = find["adjusted"]
    plot.finish(fig, ax, "On 3rd and 4th and short, the sneak converts most often" if max(a, key=lambda k: a[k][0]) == "sneak" else "On 3rd and 4th and short, the sneak is not the best play",
                f"{FIRST}-{LAST}, 3rd/4th down, 1-2 yards to go; 95% intervals. Held to the same situation: sneak {100 * a['sneak'][0]:.0f}%, other runs {100 * a['run'][0]:.0f}%, passes {100 * a['pass'][0]:.0f}%.",
                OUT / "conversion_by_play_type.png")

    # ---- 2. usage over time, and the Eagles ------------------------------------------------------------------------
    one = sy[sy.dist == 1]
    use = one.groupby(["season", "phi"]).agg(plays=("kind", "size"), sneaks=("kind", lambda k: (k == "sneak").sum())).reset_index()
    use["share"] = use.sneaks / use.plays
    teams_per = sy[~sy.phi].groupby("season").posteam.nunique()
    games_team = pbp[(pbp.season >= FIRST) & pbp.posteam.notna()].groupby(["season", "posteam"]).game_id.nunique()
    att = sy[sy.kind == "sneak"].groupby(["season", "phi"]).size().unstack(fill_value=0)
    gpt = games_team.unstack()
    lg_games = gpt.drop(columns=TEAM).sum(axis=1); phi_games = gpt[TEAM]
    usage = pd.DataFrame({
        "league_share_1yd": use[~use.phi].set_index("season").share, "phi_share_1yd": use[use.phi].set_index("season").share,
        "league_sneaks": att[False], "phi_sneaks": att[True],
        "league_sneaks_per_team_game": att[False] / lg_games, "phi_sneaks_per_game": att[True] / phi_games,
        "teams_10plus_sneaks": sy[sy.kind == "sneak"].groupby(["season", "posteam"]).size().ge(10).groupby(level=0).sum(),
    })
    usage.round(4).to_csv(OUT / "usage_by_season.csv")
    find["usage"] = {int(s): {k: (round(float(v), 4) if not float(v).is_integer() else int(v)) for k, v in r.items()} for s, r in usage.iterrows()}
    fig, ax = plt.subplots()
    ax.plot(usage.index, 100 * usage.league_share_1yd, marker="o", lw=2.2, color=plot.ACCENT, label="Rest of the league")
    ax.plot(usage.index, 100 * usage.phi_share_1yd, marker="o", lw=2.2, color=plot.ACCENT2, label="Eagles")
    for s_, v in usage.phi_share_1yd.items():
        ax.annotate(f"{100 * v:.0f}%", (s_, 100 * v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5, color=plot.ACCENT2)
    ax.set_ylim(0, 100); ax.set_ylabel("Share of 3rd/4th-and-1 plays that were sneaks (%)"); ax.set_xticks(usage.index); ax.legend(loc="upper left")
    pu = usage[(usage.index >= PUSH_FROM) & (usage.index < LAST)]
    plot.finish(fig, ax, f"Eagles: a sneak on {100 * pu.phi_share_1yd.min():.0f}-{100 * pu.phi_share_1yd.max():.0f}% of 3rd/4th-and-1 plays, {PUSH_FROM}-{LAST - 1}; the rest, {100 * pu.league_share_1yd.min():.0f}-{100 * pu.league_share_1yd.max():.0f}%",
                f"3rd and 4th and 1, every run and pass. {LAST} is through Week {find['current_through_week']}.", OUT / "usage_by_season.png")

    # Eagles' sneaks against everyone else's
    s_all = sy[sy.kind == "sneak"].reset_index(drop=True)
    eg = {}
    for era, s_ in (("all", s_all), ("push_era", s_all[s_all.season >= PUSH_FROM].reset_index(drop=True))):
        p_, o_ = s_[s_.phi], s_[~s_.phi]
        diff = p_.conv.mean() - o_.conv.mean()
        c_ = game_boot(s_, lambda x: x[x.phi].conv.mean() - x[~x.phi].conv.mean())
        adj_d = team_adjusted(s_)
        Xs, ws = design(s_.assign(grp=np.where(s_.phi, "team", "other")), "grp", ["team", "other"], "other")
        ca = game_boot_X(Xs, s_.conv.to_numpy(float), s_.game_id,
                         lambda Xb, yb: (lambda r: r["team"] - r["other"])(standardized(Xb, yb, ws, ["team", "other"], "other")), n=N_BOOT)
        obs, pval = perm_test(s_.conv, s_.phi, s_.season.astype(str) + "_" + s_.dist.astype(str))
        eg[era] = {"phi_n": int(len(p_)), "phi_conv": int(p_.conv.sum()), "phi_rate": round(float(p_.conv.mean()), 4),
                   "phi_ci": [round(x, 4) for x in wilson(p_.conv.sum(), len(p_))],
                   "other_n": int(len(o_)), "other_rate": round(float(o_.conv.mean()), 4), "other_ci": [round(x, 4) for x in wilson(o_.conv.sum(), len(o_))],
                   "diff": [round(float(diff), 4), round(float(c_[0]), 4), round(float(c_[1]), 4)],
                   "diff_adjusted": [round(adj_d, 4), round(float(ca[0]), 4), round(float(ca[1]), 4)],
                   "perm_p": round(pval, 4),
                   "phi_share_1yd": round(float(p_.dist.eq(1).mean()), 3), "other_share_1yd": round(float(o_.dist.eq(1).mean()), 3)}
    find["eagles"] = eg
    by = []
    for s_, g in s_all.groupby("season"):
        for who, gg in (("PHI", g[g.phi]), ("rest", g[~g.phi])):
            lo, hi = wilson(gg.conv.sum(), len(gg)) if len(gg) else (np.nan, np.nan)
            by.append(dict(season=s_, team=who, n=len(gg), rate=gg.conv.mean() if len(gg) else np.nan, lo=lo, hi=hi))
    by = pd.DataFrame(by)
    by.round(4).to_csv(OUT / "sneak_conversion_by_season.csv", index=False)
    find["sneak_by_season"] = {f"{int(r.season)}_{r.team}": [None if pd.isna(r.rate) else round(r.rate, 4), None if pd.isna(r.lo) else round(r.lo, 4),
                                                             None if pd.isna(r.hi) else round(r.hi, 4), int(r.n)] for r in by.itertuples()}
    fig, ax = plt.subplots()
    for who, col, off, lab in (("rest", plot.ACCENT, -0.1, "Rest of the league"), ("PHI", plot.ACCENT2, 0.1, "Eagles")):
        b = by[(by.team == who) & by.n.gt(0)]
        ax.errorbar(b.season + off, 100 * b.rate, yerr=[100 * (b.rate - b.lo), 100 * (b.hi - b.rate)], fmt="o-", color=col, ecolor=col, lw=1.6, ms=6, label=lab, capsize=0)
        if who == "PHI":
            for r in b.itertuples():
                ax.annotate(f"n={r.n}", (r.season + off, 100 * r.lo), textcoords="offset points", xytext=(0, -12), ha="center", fontsize=8, color=plot.MUTED)
    ax.set_ylim(30, 105); ax.set_ylabel("Sneaks converted (%)"); ax.set_xticks(sorted(by.season.unique())); ax.legend(loc="lower left")
    plot.finish(fig, ax, "The Eagles' sneak converts more often than other teams' sneaks" if eg["push_era"]["perm_p"] < 0.05 else "The Eagles' sneak converts about as often as other teams' sneaks",
                "QB sneaks on 3rd/4th and 1-2, with 95% intervals.", OUT / "eagles_vs_league.png")

    # team heterogeneity in the push era: are teams' sneak rates more spread than chance?
    pe = s_all[s_all.season >= PUSH_FROM]
    tt = pe.groupby("posteam").agg(n=("conv", "size"), k=("conv", "sum")).reset_index()
    tt["rate"] = tt.k / tt.n
    tt["shrunk"] = shrink_rate(tt.k, tt.n).values
    tt = tt.sort_values("shrunk", ascending=False)
    q = tt[tt.n >= 10]
    pooled = q.k.sum() / q.n.sum()
    chi = float((((q.k - q.n * pooled) ** 2) / (q.n * pooled * (1 - pooled))).sum())
    lo_phi, hi_phi = wilson(tt.set_index("posteam").k[TEAM], tt.set_index("posteam").n[TEAM])
    tt.round(4).to_csv(OUT / "team_sneaks_push_era.csv", index=False)
    rest = tt[tt.posteam != TEAM]
    find["teams_push_era"] = {"teams_10plus": int(len(q)), "chi2": round(chi, 2), "df": int(len(q) - 1),
                              "p": round(float(sps.chi2.sf(chi, len(q) - 1)), 4),
                              "p_without_phi": round(float(sps.chi2.sf(float((((q[q.posteam != TEAM].k - q[q.posteam != TEAM].n * (q[q.posteam != TEAM].k.sum() / q[q.posteam != TEAM].n.sum())) ** 2)
                                                                                / (q[q.posteam != TEAM].n * (q[q.posteam != TEAM].k.sum() / q[q.posteam != TEAM].n.sum()) * (1 - q[q.posteam != TEAM].k.sum() / q[q.posteam != TEAM].n.sum()))).sum()), len(q) - 2)), 4),
                              "phi_rank_shrunk": int(list(tt.posteam).index(TEAM) + 1), "n_teams": int(len(tt)),
                              "phi_n": int(tt.set_index("posteam").n[TEAM]), "next_most_sneaks": [str(rest.sort_values("n").iloc[-1].posteam), int(rest.n.max())],
                              "top3_shrunk": tt.head(3)[["posteam", "n", "rate", "shrunk"]].round(3).values.tolist()}
    fig, ax = plt.subplots()
    nn = np.linspace(5, max(tt.n.max(), 60), 200)
    band = np.array([wilson(pooled * n_, n_) for n_ in nn])
    ax.fill_between(nn, 100 * band[:, 0], 100 * band[:, 1], color=plot.GRID, label="95% range for a league-average team")
    ax.axhline(100 * pooled, color=plot.MUTED, lw=1, ls="--")
    o = tt[tt.posteam != TEAM]
    ax.scatter(o.n, 100 * o.rate, s=22, color=plot.ACCENT, label="Other teams")
    pr = tt[tt.posteam == TEAM].iloc[0]
    ax.scatter([pr.n], [100 * pr.rate], s=60, color=plot.ACCENT2, zorder=3, label="Eagles")
    for r in tt.sort_values("n", ascending=False).head(6).itertuples():
        ax.annotate(r.posteam, (r.n, 100 * r.rate), textcoords="offset points", xytext=(5, 3), fontsize=8, color=plot.MUTED)
    ax.set_xlabel(f"Sneaks, {PUSH_FROM}-{LAST}"); ax.set_ylabel("Converted (%)"); ax.set_ylim(40, 105); ax.legend(loc="lower right", fontsize=8.5)
    plot.finish(fig, ax, "Teams' sneak rates spread no more than chance would spread them" if find["teams_push_era"]["p"] >= 0.05 else "Teams' sneak rates differ by more than chance",
                f"Each team's sneaks, {PUSH_FROM}-{LAST}. The grey band is where a team converting at the league rate lands 95% of the time.", OUT / "team_funnel.png")

    # stability: does a team's sneak rate repeat from one season to the next?
    ts = s_all.groupby(["season", "posteam"]).agg(n=("conv", "size"), rate=("conv", "mean")).reset_index()
    ts = ts[ts.n >= 8]
    yy = ts.merge(ts.assign(season=ts.season - 1), on=["season", "posteam"], suffixes=("", "_next"))
    r_, rlo, rhi = boot_r(yy.rate, yy.rate_next, groups=yy.posteam)
    find["stability"] = {"pairs": int(len(yy)), "min_sneaks": 8, "yoy_r": [round(r_, 3), round(rlo, 3), round(rhi, 3)],
                         "phi_pairs": int((yy.posteam == TEAM).sum())}
    # split-half within the push era by odd and even weeks
    pe2 = pe.assign(odd=pe.week % 2)
    sh = pe2.groupby(["posteam", "odd"]).conv.mean().unstack().dropna()
    nh = pe2.groupby(["posteam", "odd"]).size().unstack().dropna()
    sh = sh[(nh >= 8).all(axis=1)]
    find["stability"]["split_half_r"] = round(float(sh[0].corr(sh[1])), 3); find["stability"]["split_half_teams"] = int(len(sh))

    # ---- 3. value: the repo's win-probability model and fourth-down bot (study 02 settings) ------------------------
    tf = training_frame(pbp)
    full = WPModel.fit(tf[tf.season <= LAST - 1] if LAST >= 2026 else tf)
    pbp_modern = pbp[pbp.season >= FIRST_MODERN]
    modern = add_features(pbp_modern)
    conv_m, gain = FourthDownBot.fit_convert(modern)
    fg_m = FourthDownBot.fit_fg(modern)
    punt_m = FourthDownBot.fit_punt(modern, pbp_modern)
    from projects.fourth_down_bot import kickoff_starts
    ko = kickoff_starts(pbp_modern)
    fourth_all = modern[(modern.down == 4) & modern.play_type.isin(["run", "pass", "punt", "field_goal"]) & (modern.half_seconds_remaining > 120)]
    bot = FourthDownBot(full, conv_m, fg_m, punt_m, gain, float(ko.iloc[-1]), fg_max_dist=fg_range(fourth_all))

    st = sy.dropna(subset=FEATURES).copy()
    st = st[st.qtr <= 4].reset_index(drop=True)
    st["roof_indoor"] = st.roof.isin(["dome", "closed"]).astype(int)
    wc, wf = np.empty(len(st)), np.empty(len(st))
    for season, g in st.groupby("season"):
        bot.kickoff_start = float(ko.get(season, ko.iloc[-1]))
        s = g[FEATURES].reset_index(drop=True)
        conv_wp = bot._wp_after_convert(s)
        fail4 = 1 - full.predict(_flip(s, 100 - s.yardline_100, 0, PLAY_SECONDS["go"]))
        fail3 = full.predict(_tick(s.assign(down=4), PLAY_SECONDS["go"]))
        wc[g.index] = conv_wp; wf[g.index] = np.where(s.down.values == 4, fail4, fail3)
    st["wp_swing"] = wc - wf
    # expected points: nflfastR's EP model, mean EPA of converted minus failed plays, by down
    ep_sw = st.groupby(["down", "conv"]).epa.mean().unstack()
    ep_swing = {int(d_): round(float(r[1] - r[0]), 3) for d_, r in ep_sw.iterrows()}
    st["ep_swing"] = st.down.map(ep_swing)
    find["swing"] = {"wp_mean_3rd": round(float(st[st.down == 3].wp_swing.mean()), 4), "wp_mean_4th": round(float(st[st.down == 4].wp_swing.mean()), 4),
                     "ep_3rd": ep_swing[3], "ep_4th": ep_swing[4]}

    # the edges, in conversion probability, and what they are worth on the Eagles' own sneak attempts
    pe_st = st[(st.season >= PUSH_FROM)]
    phi_sn = pe_st[pe_st.phi & (pe_st.kind == "sneak")]
    phi_games = int(pbp[(pbp.season >= PUSH_FROM) & (pbp.posteam == TEAM)].game_id.nunique())
    sneak_edge = find["sneak_minus_run"][0]          # league: a sneak over a non-QB run in the same situation
    phi_edge = eg["push_era"]["diff_adjusted"][0]     # Eagles' sneak over other teams' sneaks
    val = {}
    for name, e_, ci_ in (("league_sneak_vs_run", sneak_edge, find["sneak_minus_run"][1:]),
                          ("phi_vs_league_sneak", phi_edge, eg["push_era"]["diff_adjusted"][1:]),
                          ("phi_vs_run", sneak_edge + phi_edge, [find["sneak_minus_run"][1] + eg["push_era"]["diff_adjusted"][1], find["sneak_minus_run"][2] + eg["push_era"]["diff_adjusted"][2]])):
        wp_att = e_ * phi_sn.wp_swing.mean(); ep_att = e_ * phi_sn.ep_swing.mean()
        per_game = len(phi_sn) / phi_games
        val[name] = {"edge": round(float(e_), 4), "edge_ci": [round(float(x), 4) for x in ci_],
                     "wp_pts_per_attempt": round(100 * float(wp_att), 3), "ep_per_attempt": round(float(ep_att), 3),
                     "wp_pts_per_game": round(100 * float(wp_att * per_game), 3), "ep_per_game": round(float(ep_att * per_game), 3),
                     "wins_per_season": round(float(wp_att * per_game * 17), 3),
                     "wins_per_season_ci": [round(float(x * phi_sn.wp_swing.mean() * per_game * 17), 3) for x in ci_],
                     "points_per_season": round(float(ep_att * per_game * 17), 2)}
    find["value"] = val
    find["value_basis"] = {"phi_sneaks": int(len(phi_sn)), "phi_games": phi_games, "phi_sneaks_per_game": round(len(phi_sn) / phi_games, 3),
                           "phi_mean_wp_swing": round(float(phi_sn.wp_swing.mean()), 4), "phi_mean_ep_swing": round(float(phi_sn.ep_swing.mean()), 3)}

    # ---- the go/kick line on 4th and 1 ------------------------------------------------------------------------------
    base = dict(score_differential=0, game_seconds_remaining=2700, half_seconds_remaining=900, down=4, ydstogo=1,
                posteam_timeouts_remaining=3, defteam_timeouts_remaining=3, receive_2h_ko=1, posteam_spread=0.0,
                is_second_half=0, roof_indoor=0, season=LAST)
    grid = pd.DataFrame([dict(base, yardline_100=y_) for y_ in range(1, 100)])
    bot.kickoff_start = float(ko.iloc[-1])
    ev = bot.evaluate(grid)
    wconv = bot._wp_after_convert(grid[FEATURES])
    wfail = 1 - full.predict(_flip(grid[FEATURES], 100 - grid.yardline_100, 0, PLAY_SECONDS["go"]))
    kick = ev[["wp_fg", "wp_punt"]].max(axis=1, skipna=True)
    grid["p_model"] = ev.p_convert
    grid["wp_convert"], grid["wp_fail"], grid["wp_best_kick"] = wconv, wfail, kick
    grid["p_breakeven"] = breakeven(wconv, wfail, kick)
    # the same line on expected points, a cross-check that does not use the win-probability model
    e1 = pbp[(pbp.season.between(FIRST, LAST - 1)) & (pbp.down == 1) & pbp.qtr.isin([1, 3]) & pbp.play_type.isin(["run", "pass"])
             & ((pbp.ydstogo == 10) | ((pbp.ydstogo == pbp.yardline_100) & (pbp.yardline_100 < 10)))]
    ep1 = e1.groupby("yardline_100").ep.mean().reindex(range(1, 100)).interpolate().bfill().ffill().rolling(5, center=True, min_periods=1).mean()
    grid["p_breakeven_ep"] = ep_breakeven(ep1, grid.yardline_100, float(bot.gain_given_convert.extra.iloc[0]),
                                          bot.punt_net.predict(grid[["yardline_100"]]), ev.p_make, bot.kickoff_start)
    ep1.round(3).to_csv(OUT / "ep_first_and_ten.csv", header=["ep"])
    phi1 = s_all[(s_all.season >= PUSH_FROM) & s_all.phi & (s_all.dist == 1)].conv.mean()
    oth1 = s_all[(s_all.season >= PUSH_FROM) & ~s_all.phi & (s_all.dist == 1)].conv.mean()
    run1 = find["raw"]["run_1"][0]
    grid.round(4).to_csv(OUT / "go_line_4th_and_1.csv", index=False)
    gi = grid.set_index("yardline_100")
    find["go_line"] = {"state": "4th and 1, tied, 2nd quarter with 15:00 left in the half, even teams",
                       "p_model_midfield": round(float(gi.p_model[50]), 4),
                       "p_run_1": round(float(run1), 4), "p_league_sneak_1": round(float(oth1), 4), "p_phi_sneak_1": round(float(phi1), 4),
                       "breakeven_wp_at": {str(y_): round(float(gi.p_breakeven[y_]), 4) for y_ in (10, 25, 40, 50, 60, 70, 80, 90)},
                       "breakeven_ep_at": {str(y_): round(float(gi.p_breakeven_ep[y_]), 4) for y_ in (10, 25, 40, 50, 60, 70, 80, 90)},
                       "wp_own_30": [round(float(gi.wp_convert[70]), 4), round(float(gi.wp_best_kick[70]), 4)],
                       "own_half_spots_wp_never_go": int((grid[grid.yardline_100 > 50].p_breakeven >= 1).sum()), "own_half_spots": int((grid.yardline_100 > 50).sum()),
                       "deepest_go_wp": {k: deepest_go(grid.yardline_100, grid.p_breakeven, p_) for k, p_ in (("model", grid.p_model), ("run", run1), ("league_sneak", oth1), ("phi_sneak", phi1))},
                       "go_spots_wp": {k: go_spots(grid.p_breakeven, p_) for k, p_ in (("model", grid.p_model), ("run", run1), ("league_sneak", oth1), ("phi_sneak", phi1))}, "spots": int(len(grid)),
                       "deepest_go_ep": {k: deepest_go(grid.yardline_100, grid.p_breakeven_ep, p_) for k, p_ in (("model", grid.p_model), ("run", run1), ("league_sneak", oth1), ("phi_sneak", phi1))}}
    gl_ = find["go_line"]
    fig, ax = plt.subplots()
    ax.plot(grid.yardline_100, 100 * grid.p_breakeven, color=plot.INK, lw=2.2, label="Break-even, win-probability model (study 02)")
    ax.plot(grid.yardline_100, 100 * grid.p_breakeven_ep, color=plot.INK, lw=1.4, ls="--", label="Break-even, expected points")
    for p_, col, lab, ls in ((run1, plot.MUTED, "Non-QB run, league", ":"), (oth1, plot.ACCENT, "Sneak, rest of league", "-"), (phi1, plot.ACCENT2, "Sneak, Eagles", "-")):
        ax.axhline(100 * p_, color=col, ls=ls, lw=1.4, label=f"{lab} ({100 * p_:.0f}%)")
    ax.set_xlim(99, 1); ax.set_ylim(0, 105); ax.set_xlabel("Yards from the opponent's end zone"); ax.set_ylabel("Conversion chance needed to go (%)")
    ax.legend(loc="lower left", fontsize=8)
    ttl = ("On expected points a sneak clears the 4th-and-1 break-even everywhere"
           if gl_["deepest_go_ep"]["league_sneak"] and gl_["deepest_go_ep"]["league_sneak"] >= 90 else "A sneak moves the 4th-and-1 go line back")
    plot.finish(fig, ax, ttl, "Tied, 2nd quarter, even teams. Go when your conversion chance is above the line.", OUT / "go_line.png")

    # every real 4th and 1 since FIRST: how a sneak-level conversion chance changes the bot's call
    f4 = add_features(pbp[(pbp.season >= FIRST) & (pbp.down == 4) & (pbp.qtr <= 4) & pbp.ydstogo.eq(1)])
    f4 = f4[f4.play_type.isin(["run", "pass", "punt", "field_goal"]) & f4.qb_kneel.fillna(0).ne(1) & f4.qb_spike.fillna(0).ne(1)].dropna(subset=FEATURES)
    f4["roof_indoor"] = f4.roof.isin(["dome", "closed"]).astype(int)
    f4 = f4.reset_index(drop=True)
    outs = []
    for season, g in f4.groupby("season"):
        bot.kickoff_start = float(ko.get(season, ko.iloc[-1]))
        o = bot.evaluate(g); o.index = g.index
        s = g[FEATURES].reset_index(drop=True)
        o["wp_conv"] = np.asarray(bot._wp_after_convert(s))
        o["wp_fail"] = 1 - full.predict(_flip(s, 100 - s.yardline_100, 0, PLAY_SECONDS["go"]))
        outs.append(o)
    o = pd.concat(outs).loc[f4.index]
    kick = o[["wp_fg", "wp_punt"]].max(axis=1, skipna=True)
    f4["p_star"] = breakeven(o.wp_conv, o.wp_fail, kick)
    f4["go_model"] = o.go_boost > 0
    f4["went"] = f4.play_type.isin(["run", "pass"])
    f4["opp_half"] = f4.yardline_100 <= 50
    gl = {"n": int(len(f4)), "go_share_model": round(float(f4.go_model.mean()), 4),
          "go_share_league_sneak": round(float((oth1 >= f4.p_star).mean()), 4), "go_share_phi_sneak": round(float((phi1 >= f4.p_star).mean()), 4),
          "go_share_model_opp_half": round(float(f4[f4.opp_half].go_model.mean()), 4),
          "go_share_league_sneak_opp_half": round(float((oth1 >= f4[f4.opp_half].p_star).mean()), 4),
          "went_league": round(float(f4[f4.posteam != TEAM].went.mean()), 4),
          "went_league_push_era": round(float(f4[(f4.posteam != TEAM) & (f4.season >= PUSH_FROM)].went.mean()), 4),
          "went_phi_push_era": round(float(f4[(f4.posteam == TEAM) & (f4.season >= PUSH_FROM)].went.mean()), 4),
          "phi_push_era_n": int(((f4.posteam == TEAM) & (f4.season >= PUSH_FROM)).sum()),
          "wp_pts_league_sneak_over_model_p": round(100 * float(((oth1 - o.p_convert) * (o.wp_conv - o.wp_fail)).mean()), 3),
          "mean_p_model": round(float(o.p_convert.mean()), 4)}
    find["fourth_calls"] = gl
    f4[["season", "week", "posteam", "yardline_100", "ydstogo", "score_differential", "game_seconds_remaining", "play_type", "p_star", "go_model"]].assign(
        p_model=o.p_convert.values).round(4).to_csv(OUT / "fourth_and_one_calls.csv", index=False)

    pd.Series(find, dtype=object).to_json(OUT / "findings.json", indent=2, default_handler=str)
    for k, v in find.items():
        print(k, v)


if __name__ == "__main__":
    main()
