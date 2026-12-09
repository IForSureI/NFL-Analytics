"""16 Two-Point Decisions: after a touchdown, kick or go for two?

The question, set before I looked: coaches still kick too often, so most of the win probability lost on try decisions
comes from kicking when going for two was clearly better, and a team's cost repeats enough to rank teams.
Steps:
  1. Win probability: the production model from study 02 (nflan/wp.py, same inputs, same settings, same training
     seasons 2006 to last season). The 2024-25 out-of-sample test is repeated here with the model trained through 2023.
  2. Two-point success: the league rate since 2015 (the year the extra point moved back), with a Wilson interval,
     checked by era, season and team, and against a model that adds the offense's pregame spread.
  3. Extra-point make rate: logistic on kick distance (and its square) and roof.
  4. Both success-rate models fit on 2015-2023 and scored on 2024 on; a bot built from those fits rescores the
     test-season tries.
  5. Every try after a touchdown 2018-present: WP(kick) vs WP(go for two). Uncertainty from 30 game-bootstrap refits of
     the win-probability model and both success-rate models. A call is charged only when it misses by 1+ WP point and
     the 5th percentile of the miss across refits is above zero (study 02's rule).
  6. Model-form check: the same tries under a smooth benchmark (Stern's normal model of the final margin), and the
     late-game one-point steps of the win-probability model against real win rates.
  7. Team card by season, its repeatability, and the season's costliest calls.
Run: python -m projects.two_point_decisions
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from scipy import stats as sps
from sklearn.linear_model import LogisticRegression

from nflan import data, plot
from nflan.wp import WPModel, training_frame, add_features, brier, PBP_COLUMNS, FEATURES
from nflan.fourth import _flip
from nflan.holdout import split_seasons, brier_rows, log_loss_rows, bin_rate, paired_scores, calibration_by, flip_share
from nflan.stats import wilson, boot_r
from projects.fourth_down_bot import kickoff_starts

OUT = Path("reports/16-two-point-decisions")
N_BOOT = 30           # game-bootstrap refits, as in study 02
LAST = data.latest_season_available()
FIRST_RATE = 2015     # the extra point moved to the 15 in 2015; success rates are fit from here on
FIRST_GRADE = 2018    # tries graded from here on
TRAIN_LAST = 2023     # held-out test: fit 2015-2023, score 2024 on
KO_SECONDS = 5        # clock used by the kickoff after the try (the try itself is untimed)
PAT_DIST = 33         # standard extra-point distance since 2015
CHARGE = 1.0          # WP points: the miss a call must clear to be charged (study 02's line)
ERAS = [(2015, 2017), (2018, 2021), (2022, 2099)]
PAT_EDGES = [0, 32, 33, 37, 42, 99]
COLS = sorted(set(PBP_COLUMNS + ["play_id", "week", "extra_point_attempt", "extra_point_result", "two_point_attempt",
                                 "two_point_conv_result", "kick_distance", "roof", "posteam_score", "defteam_score", "desc"]))


# ---------------------------------------------------------------- data
def try_rows(pbp: pd.DataFrame) -> pd.DataFrame:
    """One row per touchdown that was followed by a try: the last try snap (a penalty replay keeps the try that counted).
    choice = 'two' or 'kick'; made = 1 when the try scored. score_differential on a try snap already includes the six."""
    m = ((pbp["extra_point_attempt"] == 1) | (pbp["two_point_attempt"] == 1)) & pbp["posteam"].notna()
    t = pbp[m].copy()
    t["choice"] = np.where(t["two_point_attempt"] == 1, "two", "kick")
    t["made"] = np.where(t["choice"] == "two", t["two_point_conv_result"].eq("success"),
                         t["extra_point_result"].eq("good")).astype(int)
    t = t.sort_values(["game_id", "play_id"])
    return t.drop_duplicates(["game_id", "posteam", "posteam_score", "defteam_score"], keep="last").reset_index(drop=True)


def pat_frame(tries: pd.DataFrame):
    """Kicked tries with a distance: inputs (distance, distance squared, indoor), made, rows."""
    k = tries[(tries["choice"] == "kick") & tries["kick_distance"].notna()].copy()
    k["indoor"] = k["roof"].isin(["dome", "closed"]).astype(int)
    X = np.column_stack([k["kick_distance"], k["kick_distance"] ** 2, k["indoor"]])
    return X, k["made"].to_numpy(), k


def fit_pat(tries: pd.DataFrame) -> LogisticRegression:
    X, y, _ = pat_frame(tries)
    return LogisticRegression(max_iter=2000).fit(X, y)


def pat_prob(model, indoor, dist=PAT_DIST) -> np.ndarray:
    indoor = np.asarray(indoor, float)
    d = np.full(len(indoor), float(dist))
    return model.predict_proba(np.column_stack([d, d ** 2, indoor]))[:, 1]


def two_rate(tries: pd.DataFrame) -> float:
    t = tries[tries["choice"] == "two"]
    return float(t["made"].mean())


# ---------------------------------------------------------------- decision math
def after_try(wp, s: pd.DataFrame, points, kickoff_start: float) -> np.ndarray:
    """Win probability of the scoring team after a try worth `points`: the other team receives the kickoff."""
    return 1 - wp.predict(_flip(s, np.full(len(s), kickoff_start), points, KO_SECONDS))


def try_values(wp, s: pd.DataFrame, p_two, p_pat, kickoff_start: float) -> pd.DataFrame:
    """WP(kick) = P(make) * WP(+1) + (1 - P(make)) * WP(+0); WP(two) = P(convert) * WP(+2) + (1 - P(convert)) * WP(+0).
    two_boost is in WP points (x100); rec is 'two' when going for two is worth more."""
    s = s.reset_index(drop=True)
    w0, w1, w2 = (after_try(wp, s, k, kickoff_start) for k in (0, 1, 2))
    p_two = np.broadcast_to(np.asarray(p_two, float), (len(s),)); p_pat = np.broadcast_to(np.asarray(p_pat, float), (len(s),))
    wk = p_pat * w1 + (1 - p_pat) * w0
    wt = p_two * w2 + (1 - p_two) * w0
    out = pd.DataFrame({"wp_kick": wk, "wp_two": wt, "two_boost": 100 * (wt - wk), "p_two": p_two, "p_pat": p_pat,
                        "breakeven_two": np.where(w2 - w0 > 1e-9, p_pat * (w1 - w0) / np.maximum(w2 - w0, 1e-9), np.nan)})
    out["rec"] = np.where(out["two_boost"] > 0, "two", "kick")
    return out


def gap_of(boost, choice) -> np.ndarray:
    """WP points the call gave up against the better option (0 when the call was the better one)."""
    b = np.asarray(boost, float); two = np.asarray(choice) == "two"
    return np.where(two, np.maximum(-b, 0), np.maximum(b, 0))


def grade(boost, refit_boosts: np.ndarray, choice, line: float = CHARGE):
    """Study 02's rule. Returns (wp_lost, clear_two, clear_kick). A call is charged its gap when the gap is `line`+ points
    and the 5th percentile of the gap across refits is above zero. A spot is a clear two (kick) spot when going for two is
    worth `line`+ points more (less) and the 5th percentile of that margin (its negative) across refits is above zero."""
    b = np.asarray(boost, float); R = np.asarray(refit_boosts, float)
    g = gap_of(b, choice)
    gaps = np.column_stack([gap_of(R[:, j], choice) for j in range(R.shape[1])])
    miss = (g >= line) & (np.percentile(gaps, 5, axis=1) > 0)
    clear_two = (b >= line) & (np.percentile(R, 5, axis=1) > 0)
    clear_kick = (b <= -line) & (np.percentile(-R, 5, axis=1) > 0)
    return np.where(miss, g, 0.0), clear_two, clear_kick


def point_value_check(won, w_after, made) -> dict:
    """Is the model right about what the try's points are worth? Within a set of tries, made or missed is close to a
    coin the coach does not control, so the gap in real win rates between made and missed tries measures the value of
    the points. w_after is the model's WP after the try's actual outcome. Returns, for made and missed tries, the model's
    average and the real win rate, and the gap (real minus model) for missed minus made, each with a 95% interval."""
    won = np.asarray(won, float); w = np.asarray(w_after, float); made = np.asarray(made).astype(bool)
    out = {}
    for lab, m in (("made", made), ("missed", ~made)):
        r = won[m] - w[m]; se = r.std(ddof=1) / np.sqrt(m.sum())
        out[lab] = {"n": int(m.sum()), "model": round(float(w[m].mean()), 4), "actual": round(float(won[m].mean()), 4),
                    "resid": [round(float(r.mean()), 4), round(float(r.mean() - 1.96 * se), 4), round(float(r.mean() + 1.96 * se), 4)]}
    rm, rx = won[made] - w[made], won[~made] - w[~made]
    d = rx.mean() - rm.mean(); se = np.sqrt(rx.var(ddof=1) / len(rx) + rm.var(ddof=1) / len(rm))
    out["value_model"] = round(float(w[made].mean() - w[~made].mean()), 4)
    out["value_actual"] = round(float(won[made].mean() - won[~made].mean()), 4)
    out["overstatement"] = [round(float(d), 4), round(float(d - 1.96 * se), 4), round(float(d + 1.96 * se), 4)]
    return out


STERN_SD = 13.45      # standard deviation of an NFL game's final margin about the expected margin (Stern 1991)


def stern_wp(margin, seconds_left, sd: float = STERN_SD) -> np.ndarray:
    """A smooth benchmark: the final margin is normal around today's margin with variance shrinking as the clock runs
    (Stern 1991). A tie counts as half a win. No possession, field position or timeouts: it is smooth by construction."""
    s = sd * np.sqrt(np.maximum(np.asarray(seconds_left, float), 1.0) / 3600)
    m = np.asarray(margin, float)
    return 0.5 * (sps.norm.cdf((m + 0.5) / s) + sps.norm.cdf((m - 0.5) / s))


def bench_boost(margin, seconds_left, p_two, p_pat) -> np.ndarray:
    """The go-for-two margin (WP points) under the smooth benchmark."""
    w0, w1, w2 = (stern_wp(np.asarray(margin, float) + k, seconds_left) for k in (0, 1, 2))
    p_two = np.asarray(p_two, float); p_pat = np.asarray(p_pat, float)
    return 100 * (p_two * w2 + (1 - p_two) * w0 - (p_pat * w1 + (1 - p_pat) * w0))


def late_try_values(win_rate: dict, p_two: float, p_pat: float) -> dict:
    """Go-for-two margins (WP points) late in a game from a table of win rates for the team with the ball after the kickoff,
    by its margin (-3..+3). Keys are the scoring team's margin after the touchdown, before the try."""
    W = lambda opp_margin: 1 - win_rate[opp_margin]                  # the scoring team's WP when the other team has the ball
    out = {}
    for name, d in (("up1", 1), ("tied", 0), ("down1", -1), ("down2", -2)):
        kick = p_pat * W(-(d + 1)) + (1 - p_pat) * W(-d)
        two = p_two * W(-(d + 2)) + (1 - p_two) * W(-d)
        out[name] = 100 * (two - kick)
    return out


def chi2_rates(k, n) -> tuple[float, float, int]:
    """Pearson chi-square test that every group has the same success rate: (statistic, p-value, degrees of freedom)."""
    k = np.asarray(k, float); n = np.asarray(n, float)
    tab = np.column_stack([k, n - k])
    c2, p, dof, _ = sps.chi2_contingency(tab, correction=False)
    return float(c2), float(p), int(dof)


def true_sd(k, n) -> float:
    """Spread of true rates across groups (method of moments): observed variance minus binomial noise, floored at 0."""
    k = np.asarray(k, float); n = np.asarray(n, float); p = k / n; mu = k.sum() / n.sum()
    var_obs = np.average((p - mu) ** 2, weights=n); var_noise = np.average(mu * (1 - mu) / n, weights=n)
    return float(np.sqrt(max(var_obs - var_noise, 0.0)))


def _tri(v, k=4):
    return [round(float(x), k) for x in v]


# ---------------------------------------------------------------- figures
def call_sheet_figure(sheet: pd.DataFrame, path):
    piv = sheet.pivot(index="margin", columns="minutes_left", values="two_boost").sort_index(ascending=False)
    sure = sheet.pivot(index="margin", columns="minutes_left", values="sure").sort_index(ascending=False)
    fig, ax = plt.subplots(figsize=(9.6, 8.4))
    cmap = LinearSegmentedColormap.from_list("tk", [plot.ACCENT2, "#f3e2d6", plot.PLATE, "#d4eadc", plot.ACCENT])
    lim = float(np.nanpercentile(np.abs(piv.values), 97)) or 1.0
    ax.imshow(piv.values, cmap=cmap, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            txt = ("2" if v > 0 else "K") if sure.values[i, j] else ""
            ax.text(j, i, txt, ha="center", va="center", fontsize=8, color=plot.INK if abs(v) < 0.6 * lim else plot.PLATE, fontweight="semibold")
    ax.set_xticks(range(piv.shape[1])); ax.set_xticklabels([f"{c:g}" for c in piv.columns], fontsize=8.5)
    ax.set_yticks(range(piv.shape[0])); ax.set_yticklabels([f"{r:+d}" for r in piv.index], fontsize=8.5)
    ax.set_xlabel("Minutes left in the game"); ax.set_ylabel("Score margin after the touchdown, before the try"); ax.grid(False)
    plot.finish(fig, ax, "The two-point call sheet",
                "Green: go for two; orange: kick. A letter only where 95% of refits and a smooth benchmark agree. Even teams.", path)


def _two_panels(figsize):
    """A figure with a title row and two panels, placed by hand (study 02's layout)."""
    fig = plt.figure(figsize=figsize)
    gs = fig.add_gridspec(2, 2, height_ratios=[0.01, 1], hspace=0.2, wspace=0.25, left=0.07, right=0.985, top=0.85, bottom=0.13)
    head = fig.add_subplot(gs[0, :]); head.axis("off")
    return fig, head, [fig.add_subplot(gs[1, i]) for i in range(2)]


def rates_figure(by_season: pd.DataFrame, path):
    fig, head, axes = _two_panels((12, 5.4))
    for ax_, key, name in ((axes[0], "two", "Two-point tries converted (%)"), (axes[1], "pat", "Extra points made (%)")):
        d = by_season[by_season.kind == key]
        ax_.errorbar(d.season, 100 * d.rate, yerr=np.clip([100 * (d.rate - d.lo), 100 * (d.hi - d.rate)], 0, None), fmt="o", color=plot.ACCENT, ecolor=plot.SOFT, lw=1, ms=5)
        ax_.axhline(100 * (d.k.sum() / d.n.sum()), color=plot.ACCENT2, lw=1.2, ls="--")
        ax_.set_ylabel(name); ax_.set_xticks(d.season[::2])
    axes[0].set_title("Two-point conversions", fontsize=10.5, loc="left", pad=6); axes[1].set_title("Extra points", fontsize=10.5, loc="left", pad=6)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        plot.finish(fig, head, "Success rates by season", "95% Wilson intervals; dashed line: the 2015-on average. The last season is partial.", path)


def team_rates_figure(t: pd.DataFrame, mu: float, p_value: float, path):
    fig, ax = plt.subplots(figsize=(8.6, 6))
    n = np.linspace(max(t.n.min() - 3, 5), t.n.max() + 5, 200)
    se = np.sqrt(mu * (1 - mu) / n)
    ax.fill_between(n, 100 * (mu - 1.96 * se), 100 * (mu + 1.96 * se), color=plot.GRID, lw=0)
    ax.axhline(100 * mu, color=plot.ACCENT2, lw=1.2, ls="--")
    ax.scatter(t.n, 100 * t.rate, color=plot.ACCENT, s=28, zorder=3)
    seen = {}
    for r in t.sort_values(["n", "rate", "posteam"]).itertuples():
        key = (int(r.n), round(100 * r.rate))            # teams on the same spot get their labels stacked, not overprinted
        k = seen.get(key, 0); seen[key] = k + 1
        ax.annotate(r.posteam, (r.n, 100 * r.rate), textcoords="offset points", xytext=(4, 3 + 9 * k), fontsize=7.5, color=plot.MUTED)
    ax.set_xlabel("Two-point tries"); ax.set_ylabel("Converted (%)")
    plot.finish(fig, ax, "Teams convert two-point tries at about the league rate" if p_value >= 0.05 else "Two-point rates differ by team",
                "Each team's tries pooled over the full seasons graded. Shaded: 95% of teams would land here if all had the league rate.", path)


def holdout_figure(cal_pat: pd.DataFrame, two_seasons: pd.DataFrame, train_rate: float, train: str, test: str, path):
    fig, head, axes = _two_panels((12, 5.6))
    a = axes[0]; x = np.arange(len(cal_pat))
    lo_hi = np.array([wilson(r.actual * r.n, r.n) for r in cal_pat.itertuples()])
    a.plot(x, 100 * cal_pat.pred, color=plot.ACCENT2, lw=2, marker="s", ms=4, label="Predicted")
    a.errorbar(x, 100 * cal_pat.actual, yerr=np.clip([100 * (cal_pat.actual - lo_hi[:, 0]), 100 * (lo_hi[:, 1] - cal_pat.actual)], 0, None), fmt="o", color=plot.ACCENT, ecolor=plot.SOFT, lw=1, ms=5, label="Made")
    for i, r in enumerate(cal_pat.itertuples()):
        a.annotate(f"{r.n:,}", (i, 100 * lo_hi[i, 0]), textcoords="offset points", xytext=(0, -12), ha="center", fontsize=8, color=plot.MUTED)
    a.set_xticks(x); a.set_xticklabels(cal_pat.label, fontsize=8.5); a.set_ylabel("Extra points made (%)"); a.legend(loc="lower left", fontsize=9)
    a.set_title("Extra points by distance and roof", fontsize=10.5, loc="left", pad=6)
    b = axes[1]
    b.axhline(100 * train_rate, color=plot.ACCENT2, lw=2, label=f"Predicted (rate {train})")
    b.errorbar(two_seasons.season, 100 * two_seasons.rate, yerr=np.clip([100 * (two_seasons.rate - two_seasons.lo), 100 * (two_seasons.hi - two_seasons.rate)], 0, None), fmt="o", color=plot.ACCENT, ecolor=plot.SOFT, lw=1, ms=6, label="Converted")
    for r in two_seasons.itertuples():
        b.annotate(f"{r.n:,}", (r.season, 100 * r.lo), textcoords="offset points", xytext=(0, -12), ha="center", fontsize=8, color=plot.MUTED)
    b.set_xticks(two_seasons.season); b.set_xlim(two_seasons.season.min() - 0.6, two_seasons.season.max() + 0.6)
    b.set_ylim(100 * two_seasons.lo.min() - 6, 100 * two_seasons.hi.max() + 3)
    b.set_ylabel("Two-point tries converted (%)"); b.legend(loc="lower left", fontsize=9)
    b.set_title("Two-point tries by test season", fontsize=10.5, loc="left", pad=6)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        plot.finish(fig, head, "Both success-rate models on seasons they never saw",
                    f"Fit on {train}, scored on {test}. Bars: 95% intervals. Small numbers are tries.", path)


def compliance_figure(c: pd.DataFrame, path):
    fig, ax = plt.subplots()
    for col, lo, hi, color, lab in (("two_in_two", "lo_t", "hi_t", plot.ACCENT, "Clear go-for-two spots: went for two"),
                                    ("two_in_kick", "lo_k", "hi_k", plot.ACCENT2, "Clear kick spots: went for two anyway")):
        ax.plot(c.season, 100 * c[col], marker="o", lw=2.2, color=color, label=lab)
        ax.fill_between(c.season, 100 * c[lo], 100 * c[hi], color=color, alpha=0.12, lw=0)
    ax.set_ylim(0, 100); ax.set_ylabel("Went for two (%)"); ax.set_xticks(c.season); ax.legend(loc="center right", fontsize=9)
    plot.finish(fig, ax, "How often teams went for two in the model's clear spots",
                "Spots where one option is worth 1+ WP point more in 95% of refits. Shading: 95% Wilson intervals. The last season is partial.", path)


def card_figure(cur: pd.DataFrame, season: int, r_half: float, path):
    fig, ax = plt.subplots(figsize=(8, 8.5))
    c = cur.iloc[::-1]
    ax.barh(c.posteam, c.wp_lost_per_game, color=plot.ACCENT2)
    ax.errorbar(c.wp_lost_per_game, c.posteam, xerr=[c.wp_lost_per_game - c.ci_low, c.ci_high - c.wp_lost_per_game], fmt="none", ecolor=plot.INK, lw=0.9)
    ax.set_xlabel("Win-probability points lost per game on try decisions"); ax.grid(axis="y", visible=False)
    plot.finish(fig, ax, f"{season} try decisions: a description, not a ranking",
                f"WP points lost per game on charged calls, with 90% intervals. Odd vs even weeks r = {r_half:.2f}", path)


# ---------------------------------------------------------------- main
def main():
    plot.style(); OUT.mkdir(parents=True, exist_ok=True)
    pbp = data.load_pbp(range(2006, LAST + 1), columns=COLS)
    find = {"current_season": int(LAST), "seasons": f"{FIRST_GRADE}-{LAST}", "rate_seasons": f"{FIRST_RATE}-{LAST}",
            "through_week": int(pbp[(pbp.season == LAST) & (pbp.season_type == "REG")].week.max()), "n_boot": N_BOOT,
            "charge_line": CHARGE, "pat_distance": PAT_DIST}

    # 1. win probability: study 02's model, refit with the same code, settings and seasons
    tf = training_frame(pbp)
    m_test = WPModel.fit(tf[tf.season <= 2023])
    te = tf[tf.season.isin([2024, 2025])]; p = m_test.predict(te); ok = te.vegas_wp.notna().values
    find["wp"] = {"test_plays": int(len(te)), "brier_ours": round(brier(p, te.y), 4),
                  "brier_nflfastR": round(brier(te.vegas_wp[ok], te.y[ok]), 4), "train": "2006-2023", "test": "2024-2025"}
    tr_full = tf[tf.season <= LAST - 1]
    wp = WPModel.fit(tr_full)
    ko = kickoff_starts(pbp[pbp.season >= 2016])

    # 2-3. success rates since 2015
    allt = add_features(try_rows(pbp[pbp.season >= FIRST_RATE]))
    allt["roof_indoor"] = allt.roof.isin(["dome", "closed"]).astype(int)
    two = allt[allt.choice == "two"]; kick = allt[allt.choice == "kick"]
    p2 = two_rate(allt); lo, hi = wilson(two.made.sum(), len(two))
    find["two_rate"] = _tri([p2, lo, hi]); find["two_n"] = int(len(two)); find["kick_n"] = int(len(kick))
    pat = fit_pat(allt)
    pk = kick.made.mean(); lo, hi = wilson(kick.made.sum(), len(kick))
    find["pat_rate"] = _tri([pk, lo, hi])
    find["pat_pred_33"] = {"outdoor": round(float(pat_prob(pat, [0])[0]), 4), "indoor": round(float(pat_prob(pat, [1])[0]), 4)}
    find["pat_by_roof"] = {lab: [round(float(g.made.mean()), 4), int(len(g))] for lab, g in kick.groupby(np.where(kick.roof_indoor == 1, "indoor", "outdoor"))}
    find["pat_missing_distance"] = int(kick.kick_distance.isna().sum())
    find["two_breakeven_vs_pat"] = round(float(pk / 2), 4)   # the rate at which two is worth the same expected points as a kick
    # by season, by era, by team
    rows = []
    for (kind, g) in (("two", two), ("pat", kick)):
        for se, h in g.groupby("season"):
            l, u = wilson(h.made.sum(), len(h)); rows.append(dict(kind=kind, season=int(se), k=int(h.made.sum()), n=int(len(h)), rate=h.made.mean(), lo=l, hi=u))
    by_season = pd.DataFrame(rows); by_season.round(4).to_csv(OUT / "rates_by_season.csv", index=False)
    era = {}
    two_era = two.assign(era=pd.cut(two.season, [a - 1 for a, _ in ERAS] + [2100], labels=[f"{a}-{min(b, LAST)}" for a, b in ERAS]))
    for e, g in two_era.groupby("era", observed=True):
        l, u = wilson(g.made.sum(), len(g)); era[str(e)] = [round(float(g.made.mean()), 4), round(l, 4), round(u, 4), int(len(g))]
    find["two_by_era"] = era
    eg = two_era.groupby("era", observed=True).made.agg(["sum", "size"])
    find["two_era_chi2_p"] = round(chi2_rates(eg["sum"], eg["size"])[1], 4)
    sg = two.groupby("season").made.agg(["sum", "size"])
    find["two_season_chi2_p"] = round(chi2_rates(sg["sum"], sg["size"])[1], 4)
    pg_ = kick.groupby("season").made.agg(["sum", "size"])
    find["pat_season_chi2_p"] = round(chi2_rates(pg_["sum"], pg_["size"])[1], 4)
    tw = two[(two.season >= FIRST_GRADE) & (two.season < LAST)]
    tt = tw.groupby("posteam").made.agg(k="sum", n="size").reset_index(); tt["rate"] = tt.k / tt.n
    mu_t = float(tt.k.sum() / tt.n.sum())
    c2, pv, dof = chi2_rates(tt.k, tt.n)
    se_t = np.sqrt(mu_t * (1 - mu_t) / tt.n)
    outside = tt[(tt.rate < mu_t - 1.96 * se_t) | (tt.rate > mu_t + 1.96 * se_t)]
    find["two_by_team"] = {"seasons": f"{FIRST_GRADE}-{LAST - 1}", "teams": int(len(tt)), "tries": [int(tt.n.min()), int(tt.n.max())],
                           "chi2_p": round(pv, 4), "true_sd": round(true_sd(tt.k, tt.n), 4), "outside_95": sorted(outside.posteam.tolist()),
                           "expected_outside": round(0.05 * len(tt), 1), "rate": round(mu_t, 4),
                           "best": [tt.sort_values("rate").posteam.iloc[-1], round(float(tt.rate.max()), 4), int(tt.sort_values("rate").n.iloc[-1])],
                           "worst": [tt.sort_values("rate").posteam.iloc[0], round(float(tt.rate.min()), 4), int(tt.sort_values("rate").n.iloc[0])]}
    tt.round(4).to_csv(OUT / "two_point_by_team.csv", index=False)
    # team-season split: does a team's two-point rate repeat from one season to the next?
    ts = tw.groupby(["posteam", "season"]).made.agg(k="sum", n="size").reset_index()
    yy = ts.merge(ts.assign(season=ts.season - 1), on=["posteam", "season"], suffixes=("", "_next"))
    yy = yy[(yy.n >= 3) & (yy.n_next >= 3)]
    find["two_team_yoy_r"] = _tri(boot_r(yy.k / yy.n, yy.k_next / yy.n_next, groups=yy.posteam), 3); find["two_team_yoy_pairs"] = int(len(yy))
    rates_figure(by_season, OUT / "rates_by_season.png")
    team_rates_figure(tt, mu_t, pv, OUT / "two_point_by_team.png")

    # 4. held out: fit 2015-2023, score 2024 on
    tr_, te_ = split_seasons(allt, TRAIN_LAST)
    h = {"train": f"{FIRST_RATE}-{TRAIN_LAST}", "test": f"{TRAIN_LAST + 1}-{LAST}"}
    p2_tr = two_rate(tr_); two_te = te_[te_.choice == "two"]
    l, u = wilson(two_te.made.sum(), len(two_te))
    h["two"] = {"train_rate": round(p2_tr, 4), "test_rate": _tri([two_te.made.mean(), l, u]), "n_test": int(len(two_te)),
                "games": int(two_te.game_id.nunique())}
    # a richer model: add the offense's pregame spread (a better offense converts more?)
    two_tr = tr_[tr_.choice == "two"].dropna(subset=["posteam_spread"]); two_te2 = two_te.dropna(subset=["posteam_spread"])
    lr = LogisticRegression(max_iter=1000).fit(two_tr[["posteam_spread"]], two_tr.made)
    p_sp = lr.predict_proba(two_te2[["posteam_spread"]])[:, 1]; y2 = two_te2.made.to_numpy(float)
    h["two"]["spread_coef_per_point"] = round(float(lr.coef_[0][0]), 4)
    h["two"]["brier"] = {k: _tri(v, 5) for k, v in paired_scores({"league_rate": brier_rows(np.full(len(y2), p2_tr), y2),
                                                                   "with_spread": brier_rows(p_sp, y2),
                                                                   "coin_flip": brier_rows(np.full(len(y2), 0.5), y2)}, two_te2.game_id).items()}
    # extra points
    pat_tr = fit_pat(tr_)
    Xa, ya, ka = pat_frame(tr_); Xt, yt, kt = pat_frame(te_)
    pp = pat_tr.predict_proba(Xt)[:, 1]; yt = yt.astype(float)
    table = bin_rate(ka.kick_distance, ya, PAT_EDGES)
    h["pat"] = {"n_test": int(len(yt)), "games": int(kt.game_id.nunique()), "predicted": round(float(pp.mean()), 4), "actual": round(float(yt.mean()), 4)}
    for name, fn in (("brier", brier_rows), ("log_loss", log_loss_rows)):
        h["pat"][name] = {k: _tri(v, 5) for k, v in paired_scores({"model": fn(pp, yt), "league_avg": fn(np.full(len(yt), ya.mean()), yt),
                                                                    "distance_table": fn(table(kt.kick_distance), yt)}, kt.game_id).items()}
    # calibration: distance bands and roof at the standard distance
    kt = kt.assign(pred=pp)
    band = np.select([kt.kick_distance < 33, kt.kick_distance == 33, kt.kick_distance <= 42], ["<33", "33", "34-42"], "43+")
    lab = np.where(kt.kick_distance == 33, np.where(kt.indoor == 1, "33 indoor", "33 outdoor"), band)
    cal = kt.assign(label=lab).groupby("label").agg(pred=("pred", "mean"), actual=("made", "mean"), n=("made", "size")).reindex(
        ["<33", "33 outdoor", "33 indoor", "34-42", "43+"]).dropna().reset_index()
    cal.round(4).to_csv(OUT / "holdout_pat_calibration.csv", index=False)
    h["pat"]["calibration"] = {r.label: [round(float(r.pred), 4), round(float(r.actual), 4), int(r.n)] for r in cal.itertuples()}
    two_by_test = by_season[(by_season.kind == "two") & (by_season.season > TRAIN_LAST)]
    holdout_figure(cal, two_by_test, p2_tr, h["train"], h["test"], OUT / "holdout_rates.png")
    find["holdout"] = h

    # 5. every try 2018 on
    ev = allt[(allt.season >= FIRST_GRADE) & (allt.qtr <= 4)].copy()
    ev["down"] = ev["down"].fillna(1); ev["ydstogo"] = ev["ydstogo"].fillna(10)
    ev = ev.dropna(subset=FEATURES).reset_index(drop=True)
    find["n_tries"] = int(len(ev)); find["n_two"] = int((ev.choice == "two").sum())

    # does the model value the try's points right? made against missed tries since 2015, full seasons, games not tied
    chk = allt[(allt.qtr <= 4) & (allt.season < LAST) & (allt.result != 0)].copy()
    chk["down"] = chk["down"].fillna(1); chk["ydstogo"] = chk["ydstogo"].fillna(10)
    chk = chk.dropna(subset=FEATURES)
    chk["won"] = np.where(chk.posteam == chk.home_team, chk.result > 0, chk.result < 0).astype(int)
    pv = {}
    for name, mdl, rows in (("production", wp, chk), ("held_out", m_test, chk[chk.season > TRAIN_LAST])):
        parts = []
        for se, g in rows.groupby("season", sort=False):
            kc_ = float(ko.get(se, ko.iloc[-1]))
            pts = np.where(g.made == 1, np.where(g.choice == "two", 2, 1), 0)
            wa = np.select([pts == 0, pts == 1], [after_try(mdl, g, 0, kc_), after_try(mdl, g, 1, kc_)], after_try(mdl, g, 2, kc_))
            parts.append(pd.DataFrame({"w": wa}, index=g.index))
        wa = pd.concat(parts).loc[rows.index].w.to_numpy()
        pv[name] = {}
        for kind in ("kick", "two"):
            m_ = (rows.choice == kind).to_numpy()
            pv[name][kind] = point_value_check(rows.won.to_numpy()[m_], wa[m_], rows.made.to_numpy()[m_])
        pv[name]["seasons"] = f"{int(rows.season.min())}-{int(rows.season.max())}"
    find["point_value"] = pv

    def score(wpm, rate2, patm, rows):
        outs = []
        for se, g in rows.groupby("season", sort=False):
            o = try_values(wpm, g, rate2, pat_prob(patm, g.roof_indoor), float(ko.get(se, ko.iloc[-1]))); o.index = g.index; outs.append(o)
        return pd.concat(outs).loc[rows.index]
    pt = score(wp, p2, pat, ev)
    ev = pd.concat([ev, pt], axis=1)
    test_idx = ev.index[ev.season > TRAIN_LAST]
    held = score(wp, p2_tr, pat_tr, ev.loc[test_idx])
    held_all = score(m_test, p2_tr, pat_tr, ev.loc[test_idx])

    # the call sheet: even teams, 3 timeouts each, the game's last 15 minutes (scored by the production models and every refit)
    base = dict(game_seconds_remaining=600.0, half_seconds_remaining=600.0, yardline_100=15.0, down=1.0, ydstogo=10.0,
                posteam_timeouts_remaining=3.0, defteam_timeouts_remaining=3.0, receive_2h_ko=0.0, posteam_spread=0.0, is_second_half=1.0, roof_indoor=0)
    sheet_states = pd.DataFrame([dict(base, score_differential=float(mg), game_seconds_remaining=60.0 * mn, half_seconds_remaining=60.0 * mn)
                                 for mg in range(-16, 17) for mn in (15, 12, 10, 8, 6, 5, 4, 3, 2, 1)])
    kc = float(ko.iloc[-1])
    sheet_refits = []

    # refits: win probability on resampled games (2006 to last season), both rates on resampled games since 2015
    rng = np.random.default_rng(7)
    trw = tr_full.reset_index(drop=True); gid_w = {g: i.values for g, i in trw.groupby("game_id").groups.items()}
    at = allt.reset_index(drop=True); gid_t = {g: i.values for g, i in at.groupby("game_id").groups.items()}
    kw, kt_ = list(gid_w), list(gid_t)
    boosts, boosts_h, rates_b = [], [], []
    for b in range(N_BOOT):
        w = WPModel.fit(trw.loc[np.concatenate([gid_w[k] for k in rng.choice(kw, len(kw))])], seed=b)
        tb = at.loc[np.concatenate([gid_t[k] for k in rng.choice(kt_, len(kt_))])]
        r2, pm = two_rate(tb), fit_pat(tb)
        rates_b.append((r2, float(pat_prob(pm, [0])[0])))
        sheet_refits.append(try_values(w, sheet_states, r2, pat_prob(pm, sheet_states.roof_indoor), kc).two_boost.to_numpy())
        boosts.append(score(w, r2, pm, ev).two_boost.to_numpy())
        tbt = tb[tb.season <= TRAIN_LAST]
        boosts_h.append(score(w, two_rate(tbt), fit_pat(tbt), ev.loc[test_idx]).two_boost.to_numpy())
        print("boot", b, flush=True)
    B = np.column_stack(boosts); Bh = np.column_stack(boosts_h)
    ev["two_boost_se"] = B.std(axis=1, ddof=1)
    ev["gap"] = gap_of(ev.two_boost, ev.choice)
    gaps = np.column_stack([gap_of(B[:, j], ev.choice) for j in range(B.shape[1])])
    ev["gap_p05"] = np.percentile(gaps, 5, axis=1); ev["gap_p95"] = np.percentile(gaps, 95, axis=1)
    ev["wp_lost"], ev["clear_two"], ev["clear_kick"] = grade(ev.two_boost, B, ev.choice)
    ev["charged"] = ev.wp_lost > 0
    # model-form check: the same tries under the smooth benchmark
    ev["bench_boost"] = bench_boost(ev.score_differential, ev.game_seconds_remaining, ev.p_two, ev.p_pat)
    ev["bench_gap"] = gap_of(ev.bench_boost, ev.choice)
    ev["agreed"] = ev.charged & (ev.bench_gap >= CHARGE)
    bq_ = {}
    for qq, g in ev.groupby("qtr"):
        bq_[int(qq)] = {"tree_1pt": round(float((g.two_boost.abs() >= CHARGE).mean()), 3), "bench_1pt": round(float((g.bench_boost.abs() >= CHARGE).mean()), 3),
                        "same_side": round(float((np.sign(g.two_boost) == np.sign(g.bench_boost)).mean()), 3),
                        "tree_median_abs": round(float(g.two_boost.abs().median()), 3), "bench_median_abs": round(float(g.bench_boost.abs().median()), 3),
                        "bench_max_abs": round(float(g.bench_boost.abs().max()), 3)}
    lost_all = float(ev.wp_lost.sum())
    ag = ev[ev.agreed]
    find["bench"] = {"sd": STERN_SD, "by_quarter": bq_,
                     "confirmed_share": round(float(ag.wp_lost.sum() / lost_all), 3) if lost_all > 0 else 0.0,
                     "charged_bench_under_quarter_point": round(float(ev.wp_lost[ev.charged & (ev.bench_gap < 0.25)].sum() / max(lost_all, 1e-9)), 3),
                     "agreed_calls": int(len(ag)), "agreed_lost": round(float(ag.wp_lost.sum()), 1),
                     "agreed_kicked": int((ag.choice == "kick").sum()), "agreed_went": int((ag.choice == "two").sum()),
                     "agreed_share_from_kicking": round(float(ag.wp_lost[ag.choice == "kick"].sum() / max(ag.wp_lost.sum(), 1e-9)), 3),
                     "agreed_by_quarter": {int(k): int(v) for k, v in ag.groupby("qtr").size().items()},
                     "agreed_top_states": [[int(m_), c_, int(n_)] for (m_, c_), n_ in ag.groupby(["score_differential", "choice"]).size().sort_values(ascending=False).head(3).items()]}
    find["hypothesis_testable"] = bool(find["bench"]["confirmed_share"] >= 0.5)
    find["refit_two_rate_sd"] = round(float(np.std([r[0] for r in rates_b], ddof=1)), 4)
    find["refit_pat_sd"] = round(float(np.std([r[1] for r in rates_b], ddof=1)), 4)
    find["median_two_boost_se"] = round(float(ev.two_boost_se.median()), 3)
    find["share_1pt_gaps_that_hold_up"] = round(float(ev.charged.sum() / max((ev.gap >= CHARGE).sum(), 1)), 3)
    find["clear_two_spots"] = int(ev.clear_two.sum()); find["clear_kick_spots"] = int(ev.clear_kick.sum())
    find["close_calls"] = int((ev.two_boost.abs() < CHARGE).sum())
    find["rec_two_share"] = round(float((ev.rec == "two").mean()), 4)
    # where the lost win probability comes from
    kicked = ev.charged & ev.choice.eq("kick"); went = ev.charged & ev.choice.eq("two")
    find["charged_calls"] = int(ev.charged.sum()); find["charged_kicked"] = int(kicked.sum()); find["charged_went"] = int(went.sum())
    tot = float(ev.wp_lost.sum())
    find["wp_lost_total"] = round(tot, 1)
    find["share_lost_from_kicking"] = round(float(ev.wp_lost[kicked].sum() / tot), 3) if tot > 0 else 0.0
    find["hypothesis_kicking_costs_more"] = bool(find["share_lost_from_kicking"] > 0.5)
    # sensitivity of the charged count to the line
    find["charged_by_line"] = {str(L): int(grade(ev.two_boost, B, ev.choice, L)[0].astype(bool).sum()) for L in (0.5, 1.0, 2.0)}

    # robustness: the point estimate as the average of the refits (smooths the trees' steps), and other success rates
    bag = B.mean(axis=1)
    lost_bag = grade(bag, B, ev.choice)[0]
    kb = (lost_bag > 0) & ev.choice.eq("kick").to_numpy()
    find["bagged"] = {"charged": int((lost_bag > 0).sum()), "share_lost_from_kicking": round(float(lost_bag[kb].sum() / max(lost_bag.sum(), 1e-9)), 3),
                      "wp_lost_total": round(float(lost_bag.sum()), 1), "recs_changed": round(float(((bag > 0) != (ev.two_boost > 0)).mean()), 4)}
    two_lo, two_hi = find["two_rate"][1], find["two_rate"][2]
    pat_recent = float(kick[kick.season > TRAIN_LAST].made.mean())
    shift = pat_recent - float(pat_prob(pat, kick[kick.season > TRAIN_LAST].roof_indoor).mean())
    sens = {}
    for name, r2, sh in (("two_low", two_lo, 0.0), ("two_high", two_hi, 0.0), ("pat_recent", p2, shift)):
        outs = []
        for se, g in ev.groupby("season", sort=False):
            o = try_values(wp, g, r2, np.clip(pat_prob(pat, g.roof_indoor) + sh, 0, 1), float(ko.get(se, ko.iloc[-1]))); o.index = g.index; outs.append(o)
        o = pd.concat(outs).loc[ev.index]
        sens[name] = {"recs_changed": round(float((o.rec != ev.rec).mean()), 4), "charged_flipped": int(((o.rec != ev.rec) & ev.charged).sum())}
    sens["pat_recent_rate"] = round(pat_recent, 4)
    find["rate_sensitivity"] = sens
    # where the charged calls are: by quarter
    q = ev.groupby("qtr").agg(tries=("choice", "size"), charged=("charged", "sum"), lost=("wp_lost", "sum"))
    find["by_quarter"] = {int(k): [int(r.tries), int(r.charged), round(float(r.lost), 1)] for k, r in q.iterrows()}

    # compliance by season
    rows = []
    for se, g in ev.groupby("season"):
        ct, ck = g[g.clear_two], g[g.clear_kick]
        a = wilson((ct.choice == "two").sum(), len(ct)); b_ = wilson((ck.choice == "two").sum(), len(ck))
        rows.append(dict(season=int(se), clear_two=len(ct), two_in_two=(ct.choice == "two").mean() if len(ct) else np.nan, lo_t=a[0], hi_t=a[1],
                         clear_kick=len(ck), two_in_kick=(ck.choice == "two").mean() if len(ck) else np.nan, lo_k=b_[0], hi_k=b_[1],
                         tries=len(g), went_two=(g.choice == "two").mean(), wp_lost_per_try=g.wp_lost.mean()))
    comp = pd.DataFrame(rows); comp.round(4).to_csv(OUT / "compliance_by_season.csv", index=False)
    find["compliance"] = {int(r.season): {"clear_two": int(r.clear_two), "went": [round(float(r.two_in_two), 3), round(float(r.lo_t), 3), round(float(r.hi_t), 3)],
                                          "clear_kick": int(r.clear_kick), "went_anyway": [round(float(r.two_in_kick), 3), round(float(r.lo_k), 3), round(float(r.hi_k), 3)],
                                          "two_share_all": round(float(r.went_two), 3)} for r in comp.itertuples()}
    compliance_figure(comp, OUT / "compliance.png")

    sv = try_values(wp, sheet_states, p2, pat_prob(pat, sheet_states.roof_indoor), kc)
    R = np.column_stack(sheet_refits)
    sheet = sheet_states[["score_differential", "game_seconds_remaining"]].assign(two_boost=sv.two_boost.values, two_boost_p05=np.percentile(R, 5, axis=1),
                                                                                 two_boost_p95=np.percentile(R, 95, axis=1))
    sheet["margin"] = sheet.score_differential.astype(int); sheet["minutes_left"] = sheet.game_seconds_remaining / 60
    sheet["bench_boost"] = bench_boost(sheet.score_differential, sheet.game_seconds_remaining, p2, pat_prob(pat, sheet_states.roof_indoor))
    # a letter only when the better option holds in 95% of refits and the smooth benchmark picks the same side
    sheet["sure"] = ((sheet.two_boost_p05 > 0) & (sheet.bench_boost > 0)) | ((sheet.two_boost_p95 < 0) & (sheet.bench_boost < 0))
    sheet.drop(columns=["score_differential", "game_seconds_remaining"]).round(3).to_csv(OUT / "call_sheet.csv", index=False)
    call_sheet_figure(sheet, OUT / "call_sheet.png")
    gv = lambda mg, mn: float(sheet[(sheet.margin == mg) & (sheet.minutes_left == mn)].two_boost.iloc[0])
    find["sheet"] = {"down2_2min": round(gv(-2, 2), 2), "down8_10min": round(gv(-8, 10), 2), "up5_10min": round(gv(5, 10), 2),
                     "up1_15min": round(gv(1, 15), 2), "down1_1min": round(gv(-1, 1), 2), "up6_15min": round(gv(6, 15), 2)}
    find["sheet_sure_two_cells"] = int((sheet.sure & (sheet.two_boost > 0)).sum()); find["sheet_sure_kick_cells"] = int((sheet.sure & (sheet.two_boost < 0)).sum())
    find["sheet_cells"] = int(len(sheet))
    early = pd.DataFrame([dict(base, score_differential=0.0, game_seconds_remaining=3000.0, half_seconds_remaining=1200.0, is_second_half=0.0, receive_2h_ko=1.0)])
    # the steps the late try decision uses: first down after a kickoff-like start (own 15 to own 40), 1-5 minutes left,
    # team with the ball within 3 points; real win rates against the model, full seasons through last season
    st = tr_full[tr_full.game_seconds_remaining.between(60, 300) & tr_full.down.eq(1) & tr_full.yardline_100.between(60, 85)
                 & tr_full.score_differential.between(-3, 3)].copy()
    st["p"] = wp.predict(st)
    steps = {}
    for mg, g in st.groupby("score_differential"):
        l_, u_ = wilson(g.y.sum(), len(g))
        steps[int(mg)] = [int(len(g)), round(float(g.y.mean()), 4), round(l_, 4), round(u_, 4), round(float(g.p.mean()), 4)]
    find["late_steps"] = steps
    p_out = float(pat_prob(pat, [0])[0])
    mod = late_try_values({k: v[4] for k, v in steps.items()}, p2, p_out)
    emp = late_try_values({k: v[1] for k, v in steps.items()}, p2, p_out)
    rng3 = np.random.default_rng(3)
    draws = [late_try_values({k: rng3.binomial(v[0], v[1]) / v[0] for k, v in steps.items()}, p2, p_out) for _ in range(4000)]
    find["late_decisions"] = {k: [round(mod[k], 2), round(emp[k], 2), round(float(np.percentile([d_[k] for d_ in draws], 2.5)), 2),
                                  round(float(np.percentile([d_[k] for d_ in draws], 97.5)), 2)] for k in mod}
    find["late_decisions_disagree"] = sorted(k for k, v in find["late_decisions"].items() if (v[0] > 0) != (v[1] > 0))
    find["sanity_first_quarter_tied_boost"] = round(float(try_values(wp, early, p2, pat_prob(pat, [0]), kc).two_boost.iloc[0]), 3)

    # held-out bot: flips and graded calls
    tv = ev.loc[test_idx]
    lost_h, ctwo_h, ckick_h = grade(held.two_boost, Bh, tv.choice)
    fl = {"n": int(len(tv)), "games": int(tv.game_id.nunique()),
          "rates": _tri(flip_share(tv.rec, held.rec, tv.game_id)), "rates_and_wp": _tri(flip_share(tv.rec, held_all.rec, tv.game_id))}
    flipped = (tv.rec != held.rec).values
    fl["n_flips"] = int(flipped.sum())
    fl["median_margin_flipped"] = round(float(np.median(tv.two_boost.abs()[flipped])), 3) if flipped.any() else 0.0
    fl["median_margin_all"] = round(float(tv.two_boost.abs().median()), 3)
    counted = (tv.charged | tv.clear_two | tv.clear_kick).values
    fl["counted"] = int(counted.sum()); fl["counted_flipped"] = int((counted & flipped).sum())
    fl["charged_prod"] = int(tv.charged.sum()); fl["charged_held"] = int((lost_h > 0).sum())
    fl["charged_both"] = int((tv.charged.values & (lost_h > 0)).sum())
    fl["lost_prod"] = round(float(tv.wp_lost.sum()), 1); fl["lost_held"] = round(float(lost_h.sum()), 1)
    h["flips"] = fl
    tv[["game_id", "play_id", "season", "week", "posteam", "score_differential", "choice", "rec", "two_boost", "wp_lost"]].assign(
        rec_held_out=held.rec.values, rec_all_held_out=held_all.rec.values, two_boost_held_out=held.two_boost.values, wp_lost_held_out=lost_h
    ).to_parquet(OUT / "holdout_tries.parquet", index=False)

    # 6. team card: WP points lost per game on charged calls, regular season
    reg = ev[ev.season_type == "REG"]
    allg = pbp[(pbp.season_type == "REG") & (pbp.season >= FIRST_GRADE)][["season", "posteam", "game_id", "week"]].dropna().drop_duplicates(["season", "posteam", "game_id"])
    pg = allg.merge(reg.groupby(["season", "posteam", "game_id"]).wp_lost.sum().reset_index(), on=["season", "posteam", "game_id"], how="left").fillna({"wp_lost": 0.0})
    pg = pg.merge(reg.groupby(["season", "posteam", "game_id"]).size().rename("tries").reset_index(), on=["season", "posteam", "game_id"], how="left").fillna({"tries": 0})
    card = pg.groupby(["season", "posteam"]).agg(games=("game_id", "size"), tries=("tries", "sum"), wp_lost=("wp_lost", "sum")).reset_index()
    card["wp_lost_per_game"] = card.wp_lost / card.games
    ci = {}
    for (se, tm), g in pg.groupby(["season", "posteam"]):
        v = g.wp_lost.values; bs = rng.choice(v, (2000, len(v))).mean(axis=1); ci[(se, tm)] = np.percentile(bs, [5, 95])
    card["ci_low"] = [ci[(a, b)][0] for a, b in zip(card.season, card.posteam)]; card["ci_high"] = [ci[(a, b)][1] for a, b in zip(card.season, card.posteam)]
    card.round(4).to_csv(OUT / "team_card.csv", index=False)
    full = pg[pg.season < LAST]
    half = full.assign(odd=full.week % 2).groupby(["season", "posteam", "odd"]).wp_lost.mean().unstack("odd").dropna().reset_index()
    find["card_split_half_r"] = _tri(boot_r(half[0], half[1], groups=half.posteam), 3); find["card_team_seasons"] = int(len(half))
    yr = full.groupby(["season", "posteam"]).wp_lost.mean().reset_index()
    yy = yr.merge(yr.assign(season=yr.season - 1), on=["season", "posteam"], suffixes=("", "_next"))
    find["card_yoy_r"] = _tri(boot_r(yy.wp_lost, yy.wp_lost_next, groups=yy.posteam), 3); find["card_yoy_pairs"] = int(len(yy))
    cur = card[card.season == LAST].sort_values("wp_lost_per_game", ascending=False)
    find["card_season"] = int(LAST)
    find["most_costly"] = [[r.posteam, round(r.wp_lost_per_game, 3), round(r.ci_low, 3), round(r.ci_high, 3), int(r.games)] for r in cur.head(3).itertuples()]
    find["least_costly"] = [[r.posteam, round(r.wp_lost_per_game, 3), round(r.ci_low, 3), round(r.ci_high, 3), int(r.games)] for r in cur.tail(3).itertuples()]
    find["card_teams_with_no_charge"] = int((cur.wp_lost == 0).sum())
    med = cur.wp_lost_per_game.median()
    find["card_teams_clear_of_median"] = int(((cur.ci_low > med) | (cur.ci_high < med)).sum())
    lg = card[card.season < LAST].groupby("season").apply(lambda g: g.wp_lost.sum() / g.games.sum(), include_groups=False)
    find["wp_lost_per_team_game"] = {int(k): round(float(v), 3) for k, v in lg.items()}
    find["wp_lost_per_team_game_current"] = round(float(cur.wp_lost.sum() / cur.games.sum()), 3)
    card_figure(cur, LAST, find["card_split_half_r"][0], OUT / "team_card.png")

    # the season's costliest calls
    w = ev[(ev.season == LAST) & ev.charged].sort_values("wp_lost", ascending=False).head(10)
    def clock(s):
        q_left = s % 900 if s % 900 or s == 0 else 900
        return f"{int(q_left // 60)}:{int(q_left % 60):02d}"
    costly = []
    for r in w.itertuples():
        costly.append({"week": int(r.week), "game": f"{r.away_team} at {r.home_team}", "team": r.posteam, "qtr": int(r.qtr),
                       "clock": clock(float(r.game_seconds_remaining)),
                       "score": f"{int(r.posteam_score)}-{int(r.defteam_score)}", "margin": int(r.score_differential),
                       "choice": r.choice, "rec": r.rec, "wp_lost": round(float(r.wp_lost), 2),
                       "refit_range": [round(float(r.gap_p05), 2), round(float(r.gap_p95), 2)], "bench_gap": round(float(r.bench_gap), 2), "made": int(r.made)})
    find["costliest"] = costly
    wa = ev[(ev.season == LAST) & ev.agreed].sort_values("wp_lost", ascending=False).head(10)
    find["costliest_agreed"] = [{"week": int(r.week), "game": f"{r.away_team} at {r.home_team}", "team": r.posteam, "qtr": int(r.qtr),
                                 "clock": clock(float(r.game_seconds_remaining)), "score": f"{int(r.posteam_score)}-{int(r.defteam_score)}",
                                 "choice": r.choice, "rec": r.rec, "wp_lost": round(float(r.wp_lost), 2), "bench_gap": round(float(r.bench_gap), 2),
                                 "made": int(r.made)} for r in wa.itertuples()]
    pd.DataFrame(costly).to_csv(OUT / "costliest_calls_current_season.csv", index=False)

    keep = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team", "away_team", "qtr", "game_seconds_remaining",
            "score_differential", "posteam_score", "defteam_score", "roof_indoor", "posteam_spread", "choice", "made", "p_two", "p_pat",
            "wp_kick", "wp_two", "two_boost", "two_boost_se", "rec", "gap", "gap_p05", "gap_p95", "wp_lost", "clear_two", "clear_kick",
            "bench_boost", "bench_gap", "agreed"]
    ev[keep].to_parquet(OUT / "tries_scored.parquet", index=False)
    pd.Series(find, dtype=object).to_json(OUT / "findings.json", indent=2, default_handler=str)
    for k, v in find.items():
        print(k, v)


if __name__ == "__main__":
    main()
