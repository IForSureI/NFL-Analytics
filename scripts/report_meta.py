"""Per-study presentation content for the report READMEs (see docs/report-standard.md).

build_readmes.py writes each study's findings (numbers from findings.json). This file adds what a
professional write-up needs around them: the one-line question, key-number table, what a club does
with it, equations, validation, next steps, figure placement and file descriptions.

Every study in build_readmes.REPORTS must have an entry here (tests/test_readme_standard.py checks).
Numbers in "key" and "validation" are lambdas over findings.json so a refresh keeps them current.
"""
from __future__ import annotations


def _pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def _span(v, d=2):
    """An interval's two ends, as text."""
    return f"{v[1]:+.{d}f} to {v[2]:+.{d}f}"


def _ci(v, d=2):
    """An estimate with its 95% interval, as text."""
    return f"{v[0]:+.{d}f} ({_span(v, d)})"


def class_table(f):
    """This year's new coaches: last year's wins, what teams like that won next, and the pace so far."""
    head = f"| Team | New coach | {f['last_full']} wins | Expected | Record | 17-game pace | Against expected |\n|---|---|---|---|---|---|---|\n"
    return head + "\n".join(f"| {r['team']} | {r['coach']} | {r['last_year']:.0f} | {r['expected']:.1f} | {r['record']} | {r['pace']:.1f} | {r['over']:+.1f} |" for r in f["class_now"])


def _era(f):
    return {k.strip("()").replace("'", "").replace(" ", ""): v for k, v in f["home_edge_by_era"].items()}


def _eras(f):
    return sorted({k.split(",")[0] for k in _era(f)})


def _kg(r, d=1):
    """Games to half signal, as text."""
    k = r["k_games"]
    if k is None:
        return "no measurable signal"
    return f"{k:.0f}" if k >= 100 else f"{k:.{d}f}"


def _kgci(r):
    lo, hi = r["k_games_ci"]
    lo_t = "0" if lo is None else (f"{lo:.0f}" if lo >= 100 else f"{lo:.1f}")
    hi_t = "no upper bound" if hi is None else (f"{hi:.0f}" if hi >= 100 else f"{hi:.1f}")
    return f"{lo_t} to {hi_t}"


def atlas_table(f, team=True):
    """The ranked atlas: most to least reliable over a full season, with the regression guide."""
    tg = {"Offense", "Defense", "Special teams", "Team"}
    rows = sorted([r for r in f["atlas"].values() if (r["group"] in tg) == team], key=lambda r: -r["rel_full_season"])
    head = ("| # | Metric | Trial | Split-half r (95%) | Half signal after k trials (games) | Signal in a full season | "
            "Regress after 4 / 8 / 17 games | Year-to-year r (95%) |\n|---|---|---|---|---|---|---|---|")
    out = [head]
    for i, r in enumerate(rows, 1):
        k = "no measurable signal" if r["k"] is None else f"{r['k']:,.0f} ({_kg(r)})"
        out.append(f"| {i} | {r['label']} | {r['unit']} | {r['split_half_r']:.2f} ({r['split_half_ci'][0]:.2f} to {r['split_half_ci'][1]:.2f}) | {k} | "
                   f"{100 * r['rel_full_season']:.0f}% | {100 * r['regress_4']:.0f}% / {100 * r['regress_8']:.0f}% / {100 * r['regress_17']:.0f}% | "
                   f"{r['yoy_r']:.2f} ({r['yoy_ci'][0]:.2f} to {r['yoy_ci'][1]:.2f}) |")
    return "\n".join(out)

def _holdout_tldr(f):
    """One sentence on the held-out component test, written from the result whichever way it falls."""
    h = f["holdout"]; fl = h["flips"]
    comps = [h["convert_4th"]["brier"], h["fg"]["brier"], h["punt"]["rmse"]]
    n = sum(c["model_minus_league_avg"][2] < 0 for c in comps)
    beat = "all beat" if n == 3 else f"beat in {n} of 3 cases"
    moves = "moves the go rate or the team card past its interval" if h["headline"]["moves"] else "leaves the go rate and every team on the card inside their intervals"
    return (f"Its conversion, field-goal and punt models, fit on {h['train']}, {beat} the league average on {h['test']}, and a bot fit on "
            f"those seasons alone changes {_pct(fl['components'][0], 1)} of the recommendations and {moves}.")


def _holdout_table(f):
    """Held-out scores, model against each baseline, with the paired difference and its 95% interval."""
    h = f["holdout"]
    rows = ["| Component (test plays) | Score | Model | League average | Simple table | Model minus league average | Model minus table |", "|---|---|---|---|---|---|---|"]
    d = lambda v, k: f"{v[0]:+.{k}f} ({v[1]:+.{k}f} to {v[2]:+.{k}f})"
    for key, name in (("convert_4th", "Conversion, 4th downs"), ("convert", "Conversion, 3rd and 4th downs"), ("fg", "Field goal, all attempts"),
                      ("fg_in_range", f"Field goal, {h['fg_max_dist_train']} yards and in")):
        for metric, lab in (("brier", "Brier"), ("log_loss", "Log loss")):
            s = h[key][metric]
            rows.append(f"| {name} ({h[key]['n']:,}) | {lab} | {s['model'][0]:.4f} | {s['league_avg'][0]:.4f} | {s['distance_table'][0]:.4f} | "
                        f"{d(s['model_minus_league_avg'], 4)} | {d(s['model_minus_distance_table'], 4)} |")
    s = h["punt"]["rmse"]
    rows.append(f"| Punt, opponent's start ({h['punt']['n']:,}) | RMSE, yards | {s['model'][0]:.2f} | {s['league_avg'][0]:.2f} | {s['avg_net'][0]:.2f} | "
                f"{d(s['model_minus_league_avg'], 2)} | {d(s['model_minus_avg_net'], 2)} |")
    return (f"**Held-out scores, fit on {h['train']} and scored on {h['test']}.** Lower is better. The simple table is the training-season rate by distance "
            "(conversion and field goals) or the training-season average net punt from the spot. A difference whose interval stays below zero is a win for the model.\n\n"
            + "\n".join(rows))


def _jn(xs):
    xs = list(xs)
    return " and ".join(xs) if len(xs) <= 2 else ", ".join(xs[:-1]) + " and " + xs[-1]


def draft_table(f):
    """The positions-by-round table: career AV over the curve per pick (rounds 1-7) and second-contract money (rounds 3-7 pooled)."""
    rs = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
    head = "| Position | " + " | ".join(f"Rd {r[1]}" for r in rs) + " | Rds 3-7 AV vs slot | Rds 3-7 money vs slot (pts of cap) | Rds 3-7 picks |"
    out = [head, "|---" * (len(rs) + 4) + "|"]
    for p in f["grid_av"]:
        cells = [f"{f['grid_av'][p][r]:+.1f}" + ("*" if f["grid_av_clear"][p][r] else "") for r in rs]
        x = f["r37"][p]
        av = f"{100 * x['av_rel']:+.0f}%" + ("*" if x["av_ci"][0] > 0 or x["av_ci"][1] < 0 else "")
        mo = f"{x['apy_surplus']:+.2f}" + ("*" if x["apy_ci"][0] > 0 or x["apy_ci"][1] < 0 else "")
        out.append(f"| {p} | " + " | ".join(cells) + f" | {av} | {mo} | {x['picks']} |")
    return "\n".join(out)


def _ex_skill(f):
    """Study 14: 'mostly luck' only if both sides repeat clearly less than the other plays; 'partly a skill' if the part beyond efficiency repeats."""
    rp = f["repeat"]
    if rp["off_expl_minus_non_yoy"][2] < 0 and rp["def_expl_minus_non_yoy"][2] < 0:
        return "mostly luck"
    return "partly a skill" if min(rp["off_resid_yoy"][1], rp["def_resid_yoy"][1]) > 0 else "a skill I cannot separate from efficiency"

def explosive_table(f):
    """Repeatability table for study 14."""
    st = f["stability"]
    lines = ["| Side | Number | Split-half r (95% interval) | Games to half signal | Year-to-year r (95% interval) |", "|---|---|---|---|---|"]
    for side in ("off", "def"):
        for m in ("epa", "non_epa", "expl_rate", "expl_pass_rate", "expl_run_rate", "epa_per_expl"):
            r = st[f"{side}_{m}"]
            lines.append(f"| {r['side']} | {r['label'].split(': ', 1)[1]} | {r['split_half_r']:.2f} ({r['split_half_ci'][0]:.2f} to {r['split_half_ci'][1]:.2f}) | "
                         f"{_kg(r)} ({_kgci(r)}) | {r['yoy_r']:.2f} ({r['yoy_ci'][0]:.2f} to {r['yoy_ci'][1]:.2f}) |")
    return "\n".join(lines)

def _tdl_prior_meta(f):
    t, r = f["prior_held_third"], f["prior_held_rz"]
    if t and r:
        return "my prior that both are mostly luck held"
    if not t and not r:
        return "my prior that both are mostly luck failed"
    return "my prior that both are mostly luck held for the red zone and failed for third downs" if r else "my prior that both are mostly luck held for third downs and failed for the red zone"


META = {
    "01-flag-audit": dict(
        short="Flag Audit",
        tldr=lambda f: [
            f"Road teams drew {_era(f)[_eras(f)[0] + ',subjective']:.2f} more judgment-call flags a game than home teams in {_eras(f)[0]}; since 2023 the gap has averaged {round(_era(f)[_eras(f)[-1] + ',subjective'], 2) + 0:.2f}. The drop is real per snap (95% interval {f['road_subj_drop_per_100_snaps_ci'][1]:.2f} to {f['road_subj_drop_per_100_snaps_ci'][2]:.2f} per 100 snaps) but not yet in close games only, and I picked 2023 from the chart.",
            f"Referee crews have a modest style (year-to-year r = {f['crew_yoy_r']:.2f}, 95% interval {f['crew_yoy_r_ci'][0]:.2f} to {f['crew_yoy_r_ci'][1]:.2f}); a team's flag luck does not carry over (r = {f['split_r_net']:.2f}).",
            f"Mahomes ranks #{f['rtp_mahomes'][1]} of {f['rtp_mahomes'][2]} QBs in roughing flags drawn, right at the league rate.",
        ],
        question="Do NFL flags really even out, or do some teams, quarterbacks and crews get a different game?",
        seasons=lambda f: f["seasons"],
        tags=["empirical Bayes", "Wilson intervals", "split-half reliability"],
        hero=("home_edge.png", "Road team's extra flags per game, by flag type and season."),
        figs={3: [("crew_stability.png", "A crew's flags per game in one season vs the next.")],
              5: [("qb_roughing.png", "Roughing-the-passer flags drawn per 100 dropbacks, shrunk toward the league rate, with 95% intervals.")]},
        key=lambda f: [
            ("Road team's extra judgment-call flags per game, " + _eras(f)[0], f"{_era(f)[_eras(f)[0] + ',subjective']:.2f}"),
            ("Same, " + _eras(f)[-1], f"{round(_era(f)[_eras(f)[-1] + ',subjective'], 2) + 0:.2f}"),
            ("Drop in the road gap per 100 snaps, all snaps (95% interval)", f"{f['road_subj_drop_per_100_snaps_ci'][0]:.2f} ({f['road_subj_drop_per_100_snaps_ci'][1]:.2f} to {f['road_subj_drop_per_100_snaps_ci'][2]:.2f})"),
            ("Same, close game states only", f"{f['road_subj_drop_per_100_close_snaps_ci'][0]:.2f} ({f['road_subj_drop_per_100_close_snaps_ci'][1]:.2f} to {f['road_subj_drop_per_100_close_snaps_ci'][2]:.2f})"),
            ("Crew flags per game, year-to-year r", f"{f['crew_yoy_r']:.2f} ({f['crew_yoy_r_ci'][0]:.2f} to {f['crew_yoy_r_ci'][1]:.2f})"),
            ("Team net flags, odd vs even weeks r", f"{f['split_r_net']:.2f}"),
            ("Mahomes' rank in roughing flags drawn", f"#{f['rtp_mahomes'][1]} of {f['rtp_mahomes'][2]}"),
            ("Flags that swung win probability 10+ points, per season", f"{f['big_calls_per_full_season_reg']:.0f}"),
        ],
        why=[
            "**Coaching and game prep:** the road gap that is clearly left is in neutral zone infractions and delay of game. False starts split evenly, so this data does not show that a silent count is the fix. It shows where to look on road film.",
            "**Weekly opponent and crew prep:** crews have a modest style with a wide interval (see key numbers), worth one line in the game-plan packet, not a strategy.",
            "**Expectations:** a team's flag luck does not carry over, so a bad flag differential is not a reason to change personnel by itself.",
        ],
        method_eq=[
            r"Shrunk roughing rate for quarterback $i$ (beta-binomial empirical Bayes): $\hat p_i = \dfrac{x_i + \alpha}{n_i + \alpha + \beta}$, with $\alpha, \beta$ fit to all quarterbacks.",
            r"Split-half reliability: $r\big(\bar y_{\text{odd weeks}},\ \bar y_{\text{even weeks}}\big)$ across team-seasons.",
        ],
        validation=lambda f: [
            f"Stability is tested before anything is called a skill: crews {f['crew_yoy_r']:.2f}, team flags committed {f['split_r_committed']:.2f}, drawn {f['split_r_drawn']:.2f}, net {f['split_r_net']:.2f}.",
            f"Quarterback rates are shrunk and shown with Wilson 95% intervals. {f['rtp_qbs']} quarterbacks are tested at once, so about {f['rtp_expected_above_by_chance']:g} would clear the league rate by chance; {len(f['rtp_above_league_after_correction'])} clear it after a Bonferroni correction.",
            "The home-edge drop is reported per snap, in close game states, without 2020, and for every break year, with game-bootstrap intervals.",
            "Unit tests check the flag categories on a small made-up play-by-play table (`tests/`).",
        ],
        next=["Penalty-type profiles per crew (who calls holding vs pass interference).",
              "Add tracking-era context once public player tracking covers full seasons."],
        files={"home_edge_by_season.csv": "Road minus home flags per game by season and flag type",
               "home_edge_by_era.csv": "The same by era (2016-22 vs 2023 on; the break year was chosen from the chart)",
               "objective_road_skew_by_type.csv": "Share of each rule-book flag that goes against the road team",
               "crew_flags_per_game.csv": "Flags per game by referee crew and season",
               "qb_roughing_drawn.csv": "Roughing flags drawn per QB with shrunk rates and intervals",
               "big_calls_team_season.csv": "Flags that moved win probability 10+ points, by team-season"},
    ),
    "02-fourth-down-bot": dict(
        short="Fourth-Down Bot",
        tldr=lambda f: [
            f"I built a win-probability model that comes close to nflfastR out of sample (Brier {f['brier_ours']:.4f} vs {f['brier_nflfastR_vegas_wp']:.4f} on {f['wp_test_plays']:,} plays) and a fourth-down bot on top of it. " + _holdout_tldr(f),
            f"Coaches now go for it in {_pct(f['go_rate_clear_spots'][sorted(f['go_rate_clear_spots'])[-2]])} of clear go spots, up from {_pct(f['go_rate_clear_spots'][sorted(f['go_rate_clear_spots'])[0]])} in {sorted(f['go_rate_clear_spots'])[0]}. Only spots that stay go spots when the models are refit are counted. The held-out test caught an error in the punt model; before the fix these read {_pct(f['punt_fix']['go_rate_before'][sorted(f['go_rate_clear_spots'])[-2]][0])} and {_pct(f['punt_fix']['go_rate_before'][sorted(f['go_rate_clear_spots'])[0]][0])}.",
            f"The team card is a description, not a ranking: a team's lost win probability in odd weeks predicts its even weeks at r = {f['scorecard_split_half_r']:.2f}, and {f['scorecard_teams_clear_of_median']} of 32 teams clear the league median this season.",
        ],
        question="When the math says go for it on fourth down, how often do coaches go, and can the cost be pinned on a team?",
        seasons=lambda f: "2006-" + sorted(f["go_rate_clear_spots"])[-1],
        tags=["gradient boosting", "win probability", "decision analysis", "game bootstrap"],
        hero=("go_rate_trend.png", "Go rate when going adds 2+ win-probability points."),
        figs={1: [("wp_calibration.png", "Out-of-sample calibration of my win-probability model, 2024-25.")],
              4: [("holdout_components.png", "The conversion, field-goal and punt models on seasons they were not fit on: predicted against actual, with the number of plays in each bin.")],
              7: [("team_scorecard.png", "Win-probability points lost per game on charged fourth-down calls, this season, with 90% intervals.")]},
        key=lambda f: [
            ("Brier score, my WP model (out of sample)", f"{f['brier_ours']:.4f}"),
            ("Brier score, nflfastR (same plays)", f"{f['brier_nflfastR_vegas_wp']:.4f}"),
            ("Agreement with nflfastR (r)", f"{f['corr_with_nflfastR']:.3f}"),
            ("Test plays", f"{f['wp_test_plays']:,}"),
            ("Go rate in clear go spots, " + sorted(f["go_rate_clear_spots"])[0], _pct(f["go_rate_clear_spots"][sorted(f["go_rate_clear_spots"])[0]])),
            ("Go rate in clear go spots, " + sorted(f["go_rate_clear_spots"])[-2], _pct(f["go_rate_clear_spots"][sorted(f["go_rate_clear_spots"])[-2]])),
            ("Median standard error of the go-vs-kick margin (WP points)", f"{f['median_go_boost_se']:.2f}"),
            (f"4th-down conversion Brier, held out {f['holdout']['test']} (league average)", f"{f['holdout']['convert_4th']['brier']['model'][0]:.4f} ({f['holdout']['convert_4th']['brier']['league_avg'][0]:.4f})"),
            ("Field-goal Brier, held out (league average)", f"{f['holdout']['fg']['brier']['model'][0]:.4f} ({f['holdout']['fg']['brier']['league_avg'][0]:.4f})"),
            ("Punt start RMSE in yards, held out (league average)", f"{f['holdout']['punt']['rmse']['model'][0]:.1f} ({f['holdout']['punt']['rmse']['league_avg'][0]:.1f})"),
            (f"Recommendations that change with components fit on {f['holdout']['train']} only", f"{100 * f['holdout']['flips']['components'][0]:.1f}% ({100 * f['holdout']['flips']['components'][1]:.1f}% to {100 * f['holdout']['flips']['components'][2]:.1f}%)"),
            ("Team card, odd vs even weeks r", f"{f['scorecard_split_half_r']:.2f}"),
            ("Team card, year-to-year r", f"{f['scorecard_yoy_r']:.2f}"),
            ("Longest field goal the bot offers", f"{f['fg_max_dist']:.0f} yards"),
        ],
        why=[
            "**Game day:** the same engine could produce a pregame go/kick chart by field position and distance for the head coach's call sheet.",
            "**Post-game review:** every fourth down graded against the best option, so the staff argues about inputs (our kicker, our short-yardage offense) rather than outcomes.",
            "**Front office:** the league-wide go rate is the solid number here. The team card is too noisy to judge a coach on one season.",
        ],
        method_eq=[
            r"$\text{WP}_{\text{go}} = P(\text{convert})\cdot \text{WP}(\text{first down}) + \big(1 - P(\text{convert})\big)\cdot \text{WP}(\text{opponent ball at the spot})$",
            r"$\text{WP}_{\text{FG}} = P(\text{make})\cdot \text{WP}(+3,\ \text{kickoff}) + \big(1 - P(\text{make})\big)\cdot \text{WP}(\text{opponent ball after a miss})$",
            r"A call is charged $\max_k \text{WP}_k - \text{WP}_{\text{call}}$ only when that gap is at least 1 point and its 5th percentile across game-bootstrap refits is above zero. Brier score $= \frac{1}{N}\sum_i (p_i - y_i)^2$.",
        ],
        validation=lambda f: [
            f"Trained on 2006-2023, tested on {f['wp_test_plays']:,} plays from 2024-25: Brier {f['brier_ours']:.4f} vs nflfastR {f['brier_nflfastR_vegas_wp']:.4f} on the same rows; r = {f['corr_with_nflfastR']:.3f}.",
            "Calibration plot under result 1: predicted vs actual win rate by bin, close to the 45-degree line.",
            f"The conversion, field-goal and punt models are fit on {f['holdout']['train']} and scored on {f['holdout']['test']} (result 4): Brier score and log loss against the league-average rate and a distance-only table for the two probability models, RMSE against two baselines for punts, each with a 95% interval from resampling games. Calibration by bin with counts is in `holdout_calibration.csv` and the figure under result 4.",
            f"A second bot built only from the {f['holdout']['train']} fits rescored every {f['holdout']['test']} fourth down (result 5): {100 * f['holdout']['flips']['components'][0]:.1f}% of recommendations change, and the rule for whether the headline numbers move was written before the run.",
            f"The win-probability, conversion, field-goal and punt models are refit on {f['n_boot']} resamples of games, so every recommendation carries a standard error.",
            f"The team card is tested for repeatability before it is read: split-half r = {f['scorecard_split_half_r']:.2f}, year-to-year r = {f['scorecard_yoy_r']:.2f}.",
            f"Football sanity checks: 4th-and-1 at midfield favors going ({f['sanity_4th1_midfield_go_boost']:+.1f} WP), 4th-and-10 at your own 20 favors kicking ({f['sanity_4th10_own20_go_boost']:+.1f}). The bot's arithmetic is unit-tested on a made-up model (`tests/test_logic.py`).",
            "Monotone constraints keep the model football-logical (a bigger lead never lowers WP).",
        ],
        next=["Team-specific inputs: the offense's short-yardage success and the kicker's range.",
              "Two-point decisions and end-of-half clock management.",
              "A one-page in-game chart per opponent."],
        tables=lambda f: {4: [_holdout_table(f)]},
        files={"fourth_downs_scored.parquet": "Every fourth down with WP for go, field goal and punt, and the refit standard errors",
               "holdout_scores.csv": "Held-out scores for the conversion, field-goal and punt models and their baselines, with 95% game-bootstrap intervals",
               "holdout_calibration.csv": "Held-out calibration: predicted against actual by bin, with counts",
               "holdout_fourth_downs.parquet": "Every test-season fourth down with the production and the training-seasons-only recommendation",
               "holdout_team_card.csv": "The team card under both versions of the bot",
               "team_scorecard.csv": "WP points lost per game by team and season, with 90% intervals",
               "go_rate_when_math_says_go.csv": "Go rate in clear go spots by season, with spots and Wilson intervals",
               "costliest_calls_current_season.csv": "The current season's most expensive calls",
               "wp_calibration_2024_2025.csv": "Calibration bins for the out-of-sample test",
               "kickoff_start_by_season.csv": "Average drive start after a kickoff, used by the bot",
               "model_summary.txt": "Out-of-sample Brier scores, test plays and the field-goal range"},
    ),
    "03-sack-leverage": dict(
        short="Sack Leverage",
        tldr=lambda f: [
            f"Distance decides a sack's worth: 3rd-and-1-2 takes {f['epa_lost_per_sack']['3&1-2']:.2f} expected points, 3rd-and-11+ only {f['epa_lost_per_sack']['3&11+']:.2f}. At the same distance a third-down sack costs more than a second-down sack except at 11+ yards ({f['third_minus_second_same_distance']['11+'][0]:+.2f}, interval {f['third_minus_second_same_distance']['11+'][1]:+.2f} to {f['third_minus_second_same_distance']['11+'][2]:+.2f}).",
            f"{_pct(f['share_2nd_down_sacks_to_3rd_and_11plus'])} of 2nd-down sacks leave 3rd-and-11 or longer, and the series survives only {_pct(f['series_success_after_2nd_down_sack'])} of the time.",
            f"EPA per sack does not repeat for a rusher (year-to-year r = {f['epa_per_sack_yoy_r']:.2f}, 95% interval {f['epa_per_sack_yoy_ci'][0]:.2f} to {f['epa_per_sack_yoy_ci'][1]:.2f}), so the player board is a record of the season, not a skill rating." if not f["epa_per_sack_repeats"] else
            f"EPA per sack repeats modestly for a rusher (year-to-year r = {f['epa_per_sack_yoy_r']:.2f}).",
        ],
        question="Are all sacks equal, or does the down and distance decide how much a sack is worth?",
        seasons=lambda f: "2016-now",
        tags=["expected points", "replication", "game bootstrap", "stability test"],
        hero=("epa_per_sack.png", "Expected points taken away per sack, by down and distance, with 95% intervals."),
        figs={5: [("pass_rusher_board.png", "Expected points taken by each rusher's sacks, last full season.")]},
        key=lambda f: [
            ("Average 3rd-down sack / 2nd-down sack, EPA taken", f"{f['epa_lost_3rd_down_sack_avg']:.2f} / {f['epa_lost_2nd_down_sack_avg']:.2f}"),
            ("3rd minus 2nd down at 7-10 yards", f"{f['third_minus_second_same_distance']['7-10'][0]:+.2f} ({f['third_minus_second_same_distance']['7-10'][1]:+.2f} to {f['third_minus_second_same_distance']['7-10'][2]:+.2f})"),
            ("3rd minus 2nd down at 11+ yards", f"{f['third_minus_second_same_distance']['11+'][0]:+.2f} ({f['third_minus_second_same_distance']['11+'][1]:+.2f} to {f['third_minus_second_same_distance']['11+'][2]:+.2f})"),
            ("2nd-down sacks that leave 3rd-and-11+", _pct(f["share_2nd_down_sacks_to_3rd_and_11plus"])),
            ("Series still converted after a 2nd-down sack", _pct(f["series_success_after_2nd_down_sack"])),
            ("EPA per sack, year-to-year r (rushers)", f"{f['epa_per_sack_yoy_r']:.2f} ({f['epa_per_sack_yoy_ci'][0]:.2f} to {f['epa_per_sack_yoy_ci'][1]:.2f})"),
            ("3rd-and-1-2 conversion rate (" + f["third_down_window"] + ")", f"{f['third_down_conversion_by_distance']['1-2']}%"),
        ],
        why=[
            "**Defensive game planning:** a second-down sack ends most series because it leaves third-and-long. That is the value of the sack, not of calling pressure; whether a pressure call pays depends on what it gives up when it does not get home.",
            "**Pass-rush evaluation:** when a rusher's sacks came is not a skill that repeats, so judge him on pressures and sack counts (study 07), not on the leverage of last year's sacks.",
            "**Reviewing a season:** the board shows which sacks swung the most expected points, which is useful for telling the story of a season.",
        ],
        method_eq=[r"Value of a sack $= -\text{EPA}_{\text{play}}$ (nflfastR expected points), credited half and half on shared sacks."],
        validation=lambda f: [
            "Checked against Brett Kollmann's third-down conversion table (PFF data): "
            f"{f['third_down_conversion_by_distance']['1-2']}/{f['third_down_conversion_by_distance']['3-6']}/{f['third_down_conversion_by_distance']['7-10']}/{f['third_down_conversion_by_distance']['11+']}% here vs his 62.8/46.8/34.4/16.3.",
            f"Stability before value: EPA per sack year to year r = {f['epa_per_sack_yoy_r']:.2f} ({f['epa_per_sack_yoy_pairs']} pairs), odd vs even weeks r = {f['epa_per_sack_split_half_r']:.2f} ({f['epa_per_sack_split_half_n']} rusher-seasons).",
            "Down-and-distance intervals resample games, so sacks in the same game are not treated as independent.",
        ],
        next=["Credit pressures, not only sacks, from nflverse participation data (2023 on).",
              "Split credit between the rusher who finished and the one who forced it."],
        files={"third_down_by_distance.csv": "Third-down conversion and sack rate by distance",
               "epa_lost_per_sack.csv": "EPA taken per sack by down and distance, with 95% intervals",
               "pass_rusher_board_2025.csv": "EPA taken by each rusher's sacks, last full season (descriptive)",
               "pass_rusher_board_2026.csv": "The same for the season in progress"},
    ),
    "04-luck-index": dict(
        short="Luck Index",
        tldr=lambda f: [
            f"Fumble, field-goal and close-game luck do not repeat (year-to-year r = {f['yoy_r_fumble_luck']:.2f}, {f['yoy_r_fg_luck']:.2f}, {f['yoy_r_one_score_luck']:.2f}).",
            f"Points predict next season a little better than record (r = {f['r_next_winpct_from_pythag']:.2f} vs {f['r_next_winpct_from_winpct']:.2f}; gap {f['r_pythag_minus_r_wins'][0]:.2f}, 95% interval {f['r_pythag_minus_r_wins'][1]:.2f} to {f['r_pythag_minus_r_wins'][2]:.2f}).",
            f"A win above what points predict is worth {f['next_wins_per_luck_win'][0]:.2f} wins next year (95% interval {f['next_wins_per_luck_win'][1]:.2f} to {f['next_wins_per_luck_win'][2]:.2f}); a Pythagorean win is worth {f['next_wins_per_pythag_win'][0]:.2f}.",
        ],
        question="How many wins does chance hand out, and do lucky wins carry over to the next year?",
        seasons=lambda f: "2006-now",
        tags=["Pythagorean expectation", "regression to the mean", "year-to-year stability"],
        hero=("luck_regression.png", "Wins above points this year vs change in wins next year."),
        figs={6: [("luck_2026.png", "This season: actual wins vs what points scored and allowed predict.")]},
        key=lambda f: [
            ("Fumble-recovery luck, year-to-year r", f"{f['yoy_r_fumble_luck']:.2f}"),
            ("One-score record luck, year-to-year r", f"{f['yoy_r_one_score_luck']:.2f}"),
            ("Next-year win %: r with Pythagorean win %", f"{f['r_next_winpct_from_pythag']:.2f}"),
            ("Next-year win %: r with actual win %", f"{f['r_next_winpct_from_winpct']:.2f}"),
            ("Next-year wins per Pythagorean win", f"{f['next_wins_per_pythag_win'][0]:.2f} ({f['next_wins_per_pythag_win'][1]:.2f} to {f['next_wins_per_pythag_win'][2]:.2f})"),
            ("Next-year wins per win above Pythagorean", f"{f['next_wins_per_luck_win'][0]:.2f} ({f['next_wins_per_luck_win'][1]:.2f} to {f['next_wins_per_luck_win'][2]:.2f})"),
            ("Lucky teams vs same-record teams, next-year change", f"{f['lucky_minus_matched_wins'][0]:+.1f} wins ({f['lucky_minus_matched_wins'][1]:+.1f} to {f['lucky_minus_matched_wins'][2]:+.1f})"),
            ("Unlucky teams vs same-record teams, next-year change", f"{f['unlucky_minus_matched_wins'][0]:+.1f} wins ({f['unlucky_minus_matched_wins'][1]:+.1f} to {f['unlucky_minus_matched_wins'][2]:+.1f})"),
        ],
        why=[
            "**Front office planning:** judge a season by points, not record, before extending a coach or buying at the deadline.",
            "**Projections:** start next year's win projection from Pythagorean wins.",
            "**Communication:** a simple, honest way to tell ownership how much of a record was the bounces.",
        ],
        method_eq=[r"Pythagorean win % $= \dfrac{PF^{2.37}}{PF^{2.37} + PA^{2.37}}$",
                   r"Fumble luck $=$ fumbles recovered $- \tfrac12 \times$ all fumbles in the team's games; one-score luck $=$ one-score wins $- \tfrac12 \times$ one-score games.",
                   r"Carry-over test: $W_{t+1} = a + b\,\text{Pyth}_t + c\,(W_t - \text{Pyth}_t)$, wins per 17 games. Luck carries over only if $c > 0$."],
        validation=lambda f: [
            f"Each luck type is tested for repeatability first: fumbles r = {f['yoy_r_fumble_luck']:.2f}, field goals r = {f['yoy_r_fg_luck']:.2f}, one-score games r = {f['yoy_r_one_score_luck']:.2f}.",
            f"The fall-back is tested against teams with the same record, so regression to the mean is not counted as luck. 95% intervals resample teams {f['boot_n']:,} times.",
        ],
        next=["Add drops and dropped interceptions (FTN charting, 2022 on).",
              "A weekly luck-adjusted standings table in season."],
        files={"team_season_luck.csv": "Every team-season with each luck component",
               "luck_2026.csv": "The season in progress"},
    ),
    "05-kickoff-value": dict(
        short="Kickoff Value",
        tldr=lambda f: [
            f"The new kickoff brought returns back: {_pct(f['by_season']['2023']['return_rate'])} of kickoffs returned in 2023, {_pct(f['by_season']['2025']['return_rate'])} in 2025, and drives start {f['by_season']['2025']['avg_start_own'] - f['by_season']['2023']['avg_start_own']:.1f} yards further up.",
            f"The average return lands {abs(f['returned_vs_tb_league']):.1f} yards behind a touchback, but a returner cannot choose the touchback. Against a typical return from the same landing spot, returners cannot yet be told apart (split-half r = {f['returner_split_half_r']:.2f}).",
            f"Kickers show a small repeatable spread (split-half r = {f['kicker_split_half_r']:.2f}, about {f['kicker_signal_sd']:.3f} expected points per kick), and {f['kickers_clear']} of {f['kickers_rated']} is clear of average after shrinkage.",
        ],
        question="What did the new kickoff rule do to field position, and can kickers and returners be told apart under it?",
        seasons=lambda f: "2016-" + sorted(f["by_season"])[-1],
        tags=["rule-change analysis", "special teams", "empirical Bayes", "split-half reliability"],
        hero=("kickoff_era.png", "Return rate and drive start by season, across the 2024 and 2025 rule changes."),
        figs={4: [("returners.png", "Returners since 2025: expected points per return above a typical return from the same landing spot, with 90% intervals.")]},
        key=lambda f: [
            ("Kickoffs returned, 2023 / 2025", f"{_pct(f['by_season']['2023']['return_rate'])} / {_pct(f['by_season']['2025']['return_rate'])}"),
            ("Average drive start, 2023 to 2025", f"own {f['by_season']['2023']['avg_start_own']:.1f} to {f['by_season']['2025']['avg_start_own']:.1f}"),
            ("Average return vs a touchback (2025 on)", f"{f['returned_vs_tb_league']:+.1f} yards"),
            ("Returner value over expected, split-half r", f"{f['returner_split_half_r']:.2f} ({f['returner_split_half_n']} returners)"),
            ("Kicker EPA allowed, split-half r", f"{f['kicker_split_half_r']:.2f} ({f['kicker_split_half_n']} kickers)"),
            ("Kickers / returners clear of average", f"{f['kickers_clear']} of {f['kickers_rated']} / {f['returners_clear']} of {f['returners_rated']} (about {f['returners_clear_expected_by_chance']:.0f} expected by chance)"),
        ],
        why=[
            "**Roster spots:** two seasons of the new rule do not yet separate one returner from another, so do not pay or cut on a return average alone.",
            "**Kicker evaluation:** kickoff placement shows a small repeatable effect; track it next to field goals, with its interval.",
            "**Special-teams scheme:** the value of a return by landing spot says where a kick is cheapest to give up.",
        ],
        method_eq=[r"Return value over expected $= 	ext{EPA}_{	ext{kickoff}} - \widehat{E}[	ext{EPA} \mid 	ext{landing spot}]$, receiving team's side, touchdowns and fumbles included.",
                   r"Shrunk estimate $= \dfrac{\sigma^2_{	ext{true}}}{\sigma^2_{	ext{true}} + \sigma^2_{	ext{play}}/n}\,ar{x}$."],
        validation=lambda f: [
            f"Stability before value: split-half r = {f['returner_split_half_r']:.2f} for returners and {f['kicker_split_half_r']:.2f} for kickers, so neither board is published as a ranking.",
            f"Return touchdowns ({f['return_tds_kept']}) and lost fumbles ({f['return_fumbles_lost_kept']}) are in the player sample; {f['onside_squib_dropped']} onside kicks, squibs and kicking-team recoveries are out.",
            "The rule-year touchback spot is set for every season, and the code stops if a season has none.",
        ],
        next=["Separate the kick from the coverage unit with tracking data or coverage-unit fixed effects.",
              "Re-run when the current rule has three full seasons."],
        files={"kickoffs_by_season.csv": "Kickoffs, touchback and return rates, drive start and EP by season",
               "return_value_by_landing_spot.csv": "What a return is worth by where the ball came down",
               "kickers_2025_on.csv": "Kickers since 2025: EPA allowed per kickoff vs average, raw and shrunk, with intervals",
               "returners_2025_on.csv": "Returners since 2025: EPA per return over expected, with intervals"},
    ),
    "06-pass-run": dict(
        short="Pass vs Run",
        tldr=lambda f: [
            f"Passing beat running on neutral early downs in {f['seasons_pass_better']} of {f['seasons_total']} seasons.",
            f"Teams moved slowly: early-down pass rate {_pct(f['pass_rate_by_season'][sorted(f['pass_rate_by_season'])[0]])} to {_pct(f['pass_rate_by_season'][sorted(f['pass_rate_by_season'])[-2]])}.",
            f"At team level, passing more than expected goes with better efficiency at r = {f['team_corr_pooled'][0]:.2f} (95% interval {f['team_corr_pooled'][1]:.2f} to {f['team_corr_pooled'][2]:.2f}, {f['team_seasons_pooled']} team-seasons). It is a correlation, not proof a team should pass more.",
        ],
        question="Passing has been more efficient for years. So why do teams still run, and does passing more make a team better?",
        seasons=lambda f: sorted(f["epa_gap_by_season"])[0] + "-" + sorted(f["epa_gap_by_season"])[-1],
        tags=["EPA", "pass rate over expected", "team bootstrap"],
        hero=("epa_pass_vs_run.png", "EPA per play on neutral early downs: dropbacks vs designed runs, by season."),
        figs={3: [("proe_vs_epa.png", "Team pass rate over expected vs EPA per play, every team-season, last full season labeled.")]},
        key=lambda f: [
            ("Seasons passing beat running (neutral early downs)", f"{f['seasons_pass_better']} of {f['seasons_total']}"),
            ("EPA per play gap, last full season", f"{f['epa_gap_by_season'][sorted(f['epa_gap_by_season'])[-2]]:.2f}"),
            ("Pass rate, first to last full season", f"{_pct(f['pass_rate_by_season'][sorted(f['pass_rate_by_season'])[0]])} to {_pct(f['pass_rate_by_season'][sorted(f['pass_rate_by_season'])[-2]])}"),
            ("Team pass rate over expected vs EPA, all team-seasons (r)", f"{f['team_corr_pooled'][0]:.2f} ({f['team_corr_pooled'][1]:.2f} to {f['team_corr_pooled'][2]:.2f})"),
            ("Same team, change vs change (r)", f"{f['within_team_change_corr'][0]:.2f} ({f['within_team_change_corr'][1]:.2f} to {f['within_team_change_corr'][2]:.2f})"),
            ("Last full season alone (r)", f"{f['team_corr_proe_epa_last_full']:.2f} ({f['team_corr_last_full_ci'][0]:.2f} to {f['team_corr_last_full_ci'][1]:.2f})"),
        ],
        why=[
            "**Offensive tendencies:** the league-wide edge for passing on early downs shows up in every season.",
            "**Team-specific calls:** teams that pass more than expected are a little more efficient, but good passing teams choose to pass, so the answer for one team is a personnel question, not a league average.",
            "**Opponent scouting:** pass rate over expected is a clean tendency number for the weekly packet.",
        ],
        method_eq=[r"Pass rate over expected (PROE) $=$ actual dropback rate $- \overline{\text{xpass}}$, where xpass is nflfastR's dropback probability given the situation."],
        validation=lambda f: [
            f"The pass edge holds in {f['seasons_pass_better']} of {f['seasons_total']} seasons, and its 95% interval is above zero in {f['seasons_gap_interval_above_zero']}.",
            f"The team-level link is tested on {f['team_seasons_pooled']} team-seasons and within teams, not on one season of 32 teams.",
            "Dropbacks include sacks and scrambles, so passing is charged its true cost.",
        ],
        next=["Sequencing: does an early run set up play action later (FTN charting, 2022 on)?",
              "Second-down run tendencies by personnel."],
        files={"neutral_early_downs_by_season.csv": "Plays, EPA, success rate and pass rate by season",
               "team_proe_vs_epa.csv": "Team PROE and EPA per play, every team-season"},
    ),
    "07-box-score-tax": dict(
        headline=1,
        short="The Box-Score Tax",
        tldr=lambda f: [
            f"Pressures repeat (r = {f['yoy_r_pressure_rate']:.2f}); sacks bounce (r = {f['yoy_r_sack_rate']:.2f}); sacks beyond what pressures predict barely repeat (r = {f['yoy_r_sack_luck']:.2f}).",
            f"A sack beyond what pressures predict adds about ${f['musd_per_lucky_sack_2026']:.2f}M a year to a veteran contract ({f['market_contracts']} contracts, 95% CI ${f['musd_per_lucky_sack_ci'][0]:.2f}-{f['musd_per_lucky_sack_ci'][1]:.2f}M) and predicts {f['future_sacks_per_lucky_sack']:.2f} extra sacks the next year.",
            f"Priced against a pressure, that is {f['tax_ratio']:.2f} times what it predicts (90% interval {f['tax_ratio_ci90'][0]:.2f} to {f['tax_ratio_ci90'][1]:.2f}; 95% interval {f['tax_ratio_ci95'][0]:.2f} to {f['tax_ratio_ci95'][1]:.2f}). " + ("The 95% interval excludes 1." if f['tax_ratio_ci95'][0] > 1 else "Suggestive of overpaying; the 95% interval includes 1, so it is not settled."),
        ],
        question="Do NFL teams pay pass rushers more for sacks than sacks predict, when pressures predict future sacks better?",
        seasons=lambda f: f["seasons"],
        tags=["clustered OLS", "player bootstrap", "contract valuation", "market pricing"],
        hero=("sack_tax.png", "Cost of one expected future sack bought through sack luck vs through pressures, with 90% bootstrap intervals."),
        figs={1: [("rush_stability.png", "Year-to-year stability: pressure rate vs sack rate.")],
              5: [("buy_low_rushers.png", "Sacks vs what pressures predict, last full season.")],
              8: [("coverage_stability.png", "Coverage stats: how much each one repeats.")]},
        key=lambda f: [
            ("Pressure rate, year-to-year r", f"{f['yoy_r_pressure_rate']:.2f}"),
            ("Sack rate, year-to-year r", f"{f['yoy_r_sack_rate']:.2f}"),
            ("Sack luck, year-to-year r", f"{f['yoy_r_sack_luck']:.2f}"),
            ("Sacks per pressure: edge / interior", f"{f['sacks_per_pressure_by_group']['edge']:.3f} / {f['sacks_per_pressure_by_group']['interior']:.3f}"),
            ("Paid per lucky sack, per year (2026 dollars)", f"${f['musd_per_lucky_sack_2026']:.2f}M (95% CI ${f['musd_per_lucky_sack_ci'][0]:.2f}-{f['musd_per_lucky_sack_ci'][1]:.2f}M)"),
            ("Next-year sacks per lucky sack", f"{f['future_sacks_per_lucky_sack']:.2f} (95% CI {f['future_sacks_per_lucky_sack_ci'][0]:.2f} to {f['future_sacks_per_lucky_sack_ci'][1]:.2f})"),
            ("Test ratio: relative price / relative prediction (1 = fair)", f"{f['tax_ratio']:.2f} (90% {f['tax_ratio_ci90'][0]:.2f}-{f['tax_ratio_ci90'][1]:.2f}; 95% {f['tax_ratio_ci95'][0]:.2f}-{f['tax_ratio_ci95'][1]:.2f})"),
            (f"Price per lucky sack, deals signed {f['recent_deals_label']}", f"${f['recent_deals_price'][0]:.2f}M (95% CI {f['recent_deals_price'][1]:.2f} to {f['recent_deals_price'][2]:.2f})"),
            ("Contracts / players", f"{f['market_contracts']} / {f['market_players']}"),
        ],
        why=[
            "**Free agency:** read a sack total next to the pressure total. The gap between them is the part of the platform year least likely to come back.",
            "**Negotiation:** the evidence that the market overpays for that gap is suggestive, not settled, so it is a reason to hold a line on price, not a rule.",
            "**Pro scouting:** pair the film with the pressure-to-sack gap to separate a finisher from a hot year.",
        ],
        method_eq=[
            r"$\text{sack luck}_i = \text{sacks}_i - c_g \cdot \text{pressures}_i$, where $c_g$ is the sacks-per-pressure rate of the player's group, edge or interior (see key numbers).",
            r"Price: $\dfrac{\text{APY}_i}{\text{cap}_t} = \beta_0 + \beta_1\,\text{pressures}_i + \beta_2\,\text{sack luck}_i + \beta_3\,\text{snaps}_i + \text{controls}_i + \varepsilon_i$, standard errors clustered by player. Controls: age, age squared, prior-season pressures and sacks.",
            r"Prediction: $\text{sacks}_{i,t+1} = \gamma_0 + \gamma_1\,\text{pressures}_{i,t} + \gamma_2\,\text{sack luck}_{i,t} + \gamma_3\,\text{snaps}_{i,t} + \text{controls}_{i,t} + u_{i,t}$.",
            r"Test: $T = \dfrac{\beta_2 / \beta_1}{\gamma_2 / \gamma_1}$. $T = 1$ means a lucky sack is priced in line with what it predicts.",
        ],
        validation=lambda f: [
            f"The test statistic was fixed before the run: relative price over relative prediction, players resampled {f['tax_ratio_boot_n']:,} times. It is above 1 in {100 * f['tax_ratio_share_above_1']:.0f}% of samples.",
            f"{f['robust_n']} versions of the price model (with and without age and prior-season controls, edge or interior only, multi-year deals, deals over 1% of the cap, earlier and recent deals): ${f['robust_min']:.2f}M to ${f['robust_max']:.2f}M per lucky sack; {f['robust_ci_above_zero']} of {f['robust_n']} intervals exclude zero.",
            f"One deal per player-year. Before that fix the sample double-counted tags and extensions signed in the same year.",
            "The same idea was tested on coverage stats and rejected (finding 8).",
        ],
        next=["Repeat with a second charting source (NGS or PFF pressures).",
              "Price guarantees and three-year cash, not only average per year.",
              "Add run-defense value so the contract model credits the whole player."],
        files={"rusher_contracts_with_platform.csv": "Each veteran ED/IDL contract with the platform season's stats",
               "rusher_sack_luck_board.csv": "Every rusher-season: sacks, pressures, expected sacks, sack luck",
               "free_agents_2027_rushers.csv": "2027 free-agent rushers with pressure rate and sack luck",
               "robustness_lucky_sack_price.csv": "Price per lucky sack under eight model versions",
               "models.txt": "Full regression output"},
    ),
    "08-yac-tax": dict(
        headline=1,
        short="The YAC Tax",
        tldr=lambda f: [
            f"YAC over expected is noisy per catch (r = {f['yoy_r']['avg_yac_above_expectation']:.2f}), but a season of it predicts next year like air yards ({f['predict_next_yards_per_yard']['yacoe_yds']:.2f} vs {f['predict_next_yards_per_yard']['air_yds']:.2f} yards per yard).",
            f"No YAC tax detected: ${f['musd_per_100_future_yards']['yacoe_yds']:.2f}M per 100 future yards bought through YAC over expected vs ${f['musd_per_100_future_yards']['air_yds']:.2f}M through air yards ({f['market_contracts']} veteran WR/TE contracts).",
            f"The test has low power: the price-to-prediction ratio is {f['tax_ratio']:.2f} with a 90% interval of {f['tax_ratio_ci90'][0]:.2f} to {f['tax_ratio_ci90'][1]:.2f}, so it cannot rule out a tax or a discount of about 2x.",
        ],
        question="Do teams pay receivers for yards after the catch that won't come back?",
        seasons=lambda f: f["seasons"],
        tags=["Next Gen Stats", "clustered OLS", "player bootstrap", "null result"],
        hero=("yac_tax.png", "Price per 100 future yards for each part of a receiver's production."),
        figs={1: [("receiver_stability.png", "Year-to-year stability of receiving traits.")]},
        key=lambda f: [
            ("YAC over expected per catch, year-to-year r", f"{f['yoy_r']['avg_yac_above_expectation']:.2f}"),
            ("Next-year yards per yard: YAC over expected", f"{f['predict_next_yards_per_yard']['yacoe_yds']:.2f}"),
            ("Next-year yards per yard: air yards", f"{f['predict_next_yards_per_yard']['air_yds']:.2f}"),
            ("Price per 100 future yards: YACOE / air / expected YAC", f"${f['musd_per_100_future_yards']['yacoe_yds']:.2f}M / ${f['musd_per_100_future_yards']['air_yds']:.2f}M / ${f['musd_per_100_future_yards']['xyac_yds']:.2f}M"),
            ("Test ratio: relative price / relative prediction (1 = fair)", f"{f['tax_ratio']:.2f} (90% {f['tax_ratio_ci90'][0]:.2f}-{f['tax_ratio_ci90'][1]:.2f})"),
            ("Contracts / players", f"{f['market_contracts']} / {f['market_players']}"),
        ],
        why=[
            "**Receiver evaluation:** don't discount a receiver's YAC as luck by default; a season of it predicts next year like air yards do.",
            "**Where to look for edges:** no mispricing shows up here, but the sample is too small to call the receiver market efficient.",
            "**Free agency:** the free-agent receiver list shows who leaned on YAC, as a reason to check the film, not to pass.",
        ],
        method_eq=[r"Receiving yards $=$ air yards on catches $+$ expected YAC $+$ YAC over expected (NGS), so the three parts add to the total.",
                   r"Price and prediction models regress APY share of the cap, and next-season yards, on the three parts plus targets, with standard errors clustered by player."],
        validation=lambda f: [
            f"{len(f['robustness']) - 1} robustness versions (WR only, TE only, multi-year deals, deals over 1% of the cap, 2023-2026 deals) recompute the price per 100 yards (not per future yard). YAC over expected is priced at or above air yards in {sum(r['yacoe_yds_musd_per_100'] >= r['air_yds_musd_per_100'] for r in f['robustness'][1:])} of them.",
            f"95% interval for next-year yards per YACOE yard: {f['predict_ci']['yacoe_yds'][0]:.2f}-{f['predict_ci']['yacoe_yds'][1]:.2f}, overlapping air yards.",
            f"A null result is reported as one, with its power: the ratio is above 1 in {100 * f['tax_ratio_share_above_1']:.0f}% of {f['tax_ratio_boot_n']:,} bootstrap samples.",
        ],
        next=["Route-level separation once public route data allows it.", "Tight ends below the NGS qualifying line."],
        files={"receivers_2025.csv": "Last full season: each receiver's yards split three ways",
               "free_agents_2027_receivers.csv": "2027 free-agent receivers",
               "robustness_price_per_100_yards.csv": "Price per 100 yards under each model version",
               "models.txt": "Full regression output"},
    ),
    "09-run-game-value": dict(
        headline=1,
        short="Run Game Value",
        tldr=lambda f: [
            f"The blocking part of yards per carry repeats more than the back's part (expected YPC r = {f['yoy_r']['xypc']:.2f} vs RYOE per carry r = {f['yoy_r']['ryoe_pc']:.2f}; {f['yoy_r_150car']['xypc']:.2f} vs {f['yoy_r_150car']['ryoe_pc']:.2f} for 150+ carry backs), and no rushing stat predicts next season's rushing EPA well.",
            f"Inconclusive on {f['market_contracts']} contracts: I expected teams to pay blocked yards like the back's own, and the data neither shows that nor rules it out. Holding carries fixed, +1 yard over expected per carry adds ${f['musd_per_ypc_part']['ryoe_pc']:.2f}M a year vs ${f['musd_per_ypc_part']['xypc']:.2f}M for +1 expected yard per carry ({f['market_contracts']} contracts); per yard the gap is {f['price_ratio_ryoe_to_expected_yard']:.2f}x but fades to {f['robust_ratio']['plus platform carries']:.2f}x with workload controlled.",
            f"Per carry, both parts predict next season about equally (+1 yard per carry of each adds {f['predict_next_ypc_per']['ryoe_pc']:.2f} vs {f['predict_next_ypc_per']['xypc']:.2f} to next season's yards per carry), so I found no mispricing, though a per-carry price gap under about ${f['price_per_carry_min_detectable_musd']:.1f}M would be too small for this sample to detect; includes the {f['fa_class']} free-agent backs, every name news-checked.",
        ],
        question="How much of a running back's production is his, and do contracts pay for that part?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["Next Gen Stats", "clustered OLS", "bootstrap", "contract valuation", "null result"],
        hero=("rb_price.png", "What contracts pay for each part of yards per carry, and what each part predicts next season."),
        figs={1: [("stability.png", "Year-to-year stability of rushing stats, with 95% intervals.")],
              2: [("team_changers.png", "Stability for backs who stayed vs backs who changed teams.")],
              3: [("predict_epa.png", "What predicts next season's rushing EPA per carry.")],
              6: [("free_agent_rbs.png", "The 2027 free-agent backs by rush yards over expected per carry.")]},
        key=lambda f: [
            ("Expected yards per carry, year-to-year r", f"{f['yoy_r']['xypc']:.2f}"),
            ("RYOE per carry, year-to-year r (150+ carry backs)", f"{f['yoy_r']['ryoe_pc']:.2f} ({f['yoy_r_150car']['ryoe_pc']:.2f})"),
            ("Raw yards per carry, year-to-year r", f"{f['yoy_r']['ypc']:.2f}"),
            ("Best r with next-season EPA per carry", f"{max(f['r_next_epa'].values()):.2f}"),
            ("Paid per 100 yards: over expected / expected (2026 dollars)", f"${f['musd_per_100_yards']['ryoe_yds']:.2f}M / ${f['musd_per_100_yards']['x_yds']:.2f}M"),
            ("Next-season YPC per +1 YPC: over expected / expected", f"{f['predict_next_ypc_per']['ryoe_pc']:.2f} / {f['predict_next_ypc_per']['xypc']:.2f}"),
            ("Back-to-back pairs (backs) / contracts (backs)", f"{f['pairs']} ({f['pair_players']}) / {f['market_contracts']} ({f['market_players']})"),
        ],
        why=[
            "**Free agency:** split a back's yards per carry before paying for it; about half of what repeats is the expected part, which depends on the line, the box and his role.",
            "**Contract talks:** the market pays for yards per carry, not workload; a big carry total is not worth paying for in itself.",
            "**Expectations:** rushing EPA per carry barely carries over for any back, so a contract should not assume last year's efficiency comes back.",
        ],
        method_eq=[
            r"Yards per carry $=$ expected yards per carry $+$ RYOE per carry (NGS), so the two parts add to the total.",
            r"Price: $\dfrac{\text{APY}_i}{\text{cap}_t} = \beta_0 + \beta_1\,\text{expected yds}_i + \beta_2\,\text{RYOE}_i + \beta_3\,\text{rush TD}_i + \beta_4\,\text{rec yds}_i + \varepsilon_i$, standard errors clustered by player.",
            r"Prediction per carry: $\text{YPC}_{i,t+1} = \gamma_0 + \gamma_1\,\text{xYPC}_{i,t} + \gamma_2\,\text{RYOE per carry}_{i,t} + u_{i,t}$, weighted by next-season carries.",
        ],
        validation=lambda f: [
            f"{f['robust_n']} versions of the price model (age controls, deals over 1% of the cap, multi-year deals, 2019-2022 and 2023-2026 deals, no receiving control, plus platform carries, NGS's own expected-yards column): yards over expected are paid {f['robust_ratio_min']:.2f} to {f['robust_ratio_max']:.2f} times as much as expected yards; the difference is significant (p < 0.05) in {f['robust_diff_significant']} of {f['robust_n']}. Weak versions are in the table, not hidden.",
            f"Every year-to-year r carries a 95% interval from 1,000 bootstrap samples that resample backs. Weighting pairs by carries: expected YPC {f['yoy_r_carry_weighted']['xypc']:.2f}, RYOE per carry {f['yoy_r_carry_weighted']['ryoe_pc']:.2f}.",
            f"A bigger-sample check on raw yards per carry (every back with 100+ carries in back-to-back seasons, {f['pbp_100car_pairs']} pairs): r = {f['pbp_100car_yoy_r_ypc']:.2f}.",
            f"Adding platform carries to the season-yards prediction leaves a yard over expected at {f['predict_plus_carries_per']['ryoe_yds']:.2f} future yards and an expected yard at {f['predict_plus_carries_per']['x_yds']:.2f} (interval {f['predict_plus_carries_ci']['x_yds'][0]:.2f} to {f['predict_plus_carries_ci']['x_yds'][1]:.2f}).",
            "An independent review re-ran the study, checked every number against findings.json and news-checked the main free-agent list; its corrections (a team-change coding bug, duplicate same-year contracts, an over-read workload model) are in this version.",
        ],
        next=["Separate line play from the back with blocking data (run-block win rates) once public.",
              "Add pass protection and receiving value per snap so the contract model credits the whole back.",
              "Rookie-contract backs: what a draft pick at RB buys compared with a veteran at the same price."],
        files={"back_to_back_seasons.csv": "Each back's stats in back-to-back qualified seasons, with team changes",
               "rb_contracts_with_platform.csv": "Each veteran RB contract with the platform season's NGS split",
               "robustness_price_per_100_yards.csv": "Price per 100 yards and the p-value of the difference under nine model versions",
               "free_agents_2027_rbs.csv": "2027 free-agent backs: RYOE, shrunk RYOE, expected YPC, value flag, news note",
               "free_agents_2027_rbs_no_ngs.csv": "2027 free-agent backs with 100+ carries but under 100 in NGS season rows, with news notes",
               "models.txt": "Full regression output"},
    ),
    "10-draft-value": dict(
        headline=1,
        short="Draft Value",
        tldr=lambda f: [
            f"The value of a pick falls steeply through round 1 and flattens after: on the smoothed curve pick 32 keeps {100 * f['av_share_of_top5']['32']:.0f}% of a top-five pick's career AV and pick 100 {100 * f['av_share_of_top5']['100']:.0f}% ({f['picks']:,} picks, drafts {f['draft_classes']}).",
            f"In rounds 3-7, linemen beat their slot in career AV (OT {100 * f['r37']['OT']['av_rel']:+.0f}%, IOL {100 * f['r37']['IOL']['av_rel']:+.0f}%, IDL {100 * f['r37']['IDL']['av_rel']:+.0f}%, intervals clear of zero) but second-contract money does not clearly confirm it; the only clear money gap is running backs ({f['r37']['RB']['apy_surplus']:+.2f} points of cap a year, {100 * f['r37']['RB']['apy_rel']:+.0f}% vs slot), and the two measures disagree most on quarterbacks and tight ends (rank r across 11 positions {f['r37_rank_corr_av_apy']:.2f}, {f['r37_rank_corr_av_apy_no_qb']:.2f} without quarterbacks).",
            f"By a rule set before the results, the three clearest inefficiencies are {', '.join(x['pos'] + ' (' + x['direction'] + ')' for x in f['inefficiencies'])}: clear in AV, same direction but not clear in contract APY, and {' and '.join(sorted(set.intersection(*[set(p for p, _ in v) for v in f['rule_versions'].values()]))) or 'no position'} stays in the top three under every alternative I tried. Only {100 * f['share_beat_slot_all']:.0f}% of late-round picks beat their slot, so no position is a safe bet (best Sharpe ratio {f['r37'][f['r37_by_sharpe'][0]]['sharpe']:+.2f}).",
        ],
        question="In rounds 3-7, which positions return the most value per pick, and are some positions drafted too late?",
        seasons=lambda f: f"drafts {f['draft_classes']}",
        tags=["pick-value curve", "kernel smoothing", "bootstrap", "cross-validation", "contract valuation"],
        hero=("gm_one_page.png", "Rounds 3-7 by position: career AV, second-contract money and second-contract rate, each against the average pick at the same slots."),
        figs={1: [("pick_value_curve.png", "The pick-value curve in career AV and second-contract money.")],
              2: [("surplus_heatmap.png", "Career AV over the curve by position and round.")],
              4: [("hit_rates.png", "Starter and second-contract rates against the rate expected at the same picks.")],
              5: [("risk_return.png", "Mean surplus against its spread, rounds 3-7 (MacKelvie's Sharpe ratio).")]},
        tables=lambda f: {2: ["**Positions by round.** Career AV over the pick-value curve per pick (rounds 1-2 for reference), and rounds 3-7 pooled in AV (% vs slot) and second-contract money (APY points of cap a year). * = 95% bootstrap interval clear of zero.", draft_table(f)]},
        key=lambda f: [
            ("Picks (drafts) / rounds 3-7", f"{f['picks']:,} ({f['draft_classes']}) / {f['picks_r37']:,}"),
            ("Pick 32 / pick 100 as a share of a top-five pick (career AV)", f"{100 * f['av_share_of_top5']['32']:.0f}% / {100 * f['av_share_of_top5']['100']:.0f}%"),
            ("Rounds 3-7 positions clear of the slot in AV (after Holm)", f"{len(f['r37_av_clear'])} of 11 ({len(f['r37_av_holm_clear'])})"),
            ("Rounds 3-7 positions clear of the slot in second-contract money", f"{len(f['r37_apy_clear'])} of 11 ({', '.join(f['r37_apy_clear']) or 'none'})"),
            ("Rank correlation, AV vs money, 11 positions (without QB)", f"{f['r37_rank_corr_av_apy']:.2f} ({f['r37_rank_corr_av_apy_no_qb']:.2f})"),
            ("OT / IOL / IDL career AV vs slot", f"{100 * f['r37']['OT']['av_rel']:+.0f}% / {100 * f['r37']['IOL']['av_rel']:+.0f}% / {100 * f['r37']['IDL']['av_rel']:+.0f}%"),
            ("RB second-contract APY vs slot (95% interval)", f"{f['r37']['RB']['apy_surplus']:+.2f} pts of cap ({f['r37']['RB']['apy_ci'][0]:+.2f} to {f['r37']['RB']['apy_ci'][1]:+.2f})"),
            ("Late-round picks that beat their slot", f"{100 * f['share_beat_slot_all']:.0f}%"),
        ],
        why=[
            "**Draft room:** on a tie in rounds 3-7, the evidence leans to the interior lineman over the corner or the running back; it is a tiebreaker, not a reason to reach.",
            "**Trade value:** the curve says what a pick is expected to return, so a pick-for-pick trade can be checked against it in AV or in second-contract money.",
            "**Roster planning:** late-round running backs return less second-contract money than their slot and late-round quarterbacks rarely become starters, so a depth chart that counts on either is a depth chart with a hole.",
        ],
        method_eq=[
            r"Curve: $\hat{y}(p) = \text{isotonic}\!\left(\dfrac{\sum_i K_h(\log p - \log p_i)\, y_i}{\sum_i K_h(\log p - \log p_i)}\right)$, Gaussian $K_h$, bandwidth $h$ chosen by leaving out one draft class at a time.",
            r"Surplus of pick $i$: $s_i = y_i - \hat{y}(p_i)$; a position's value over the curve is $\bar{s}$ over its picks, and AV vs slot is $\bar{y}/\bar{\hat{y}} - 1$.",
            r"Sharpe ratio for position $g$: $\bar{s}_g / \text{sd}(s_g)$, rounds 3-7.",
        ],
        validation=lambda f: [
            f"Out of sample: fit on all classes but one, scored on the class left out, the smoothed curve beats plain round averages for every outcome (career AV {f['curve_cv']['w_av_adj']['improvement_pct']:.1f}%, money {f['curve_cv']['apy_pct']['improvement_pct']:.1f}%, starter {f['curve_cv']['started']['improvement_pct']:.1f}%, second contract {f['curve_cv']['second']['improvement_pct']:.1f}%, snaps {f['curve_cv']['snap_games']['improvement_pct']:.1f}% lower squared error).",
            f"{f['robust_n']} versions of the rounds 3-7 position test (classes {f['draft_classes'].split('-')[0]}-2017 only, 2011-2021 only, 2019-2021 left out, AV not class-scaled, AV for the drafting team, positions from the draft label only, second-contract money in a 2-5 and a 3-6 year window, second-contract rate, rookie-deal snaps, starter rate) are in `robustness_rounds_3_7.csv`. OT and IOL keep their sign in {f['robust_sign_agree']['OT']} and {f['robust_sign_agree']['IOL']} of {f['robust_n']}; RB stays below its slot in {f['robust_sign_agree']['RB']} of {f['robust_n']}; TE flips in {f['robust_n'] - f['robust_sign_agree']['TE']} (below in AV, above in starts).",
            f"A bootstrap that resamples whole draft classes instead of picks keeps the same AV result ({_jn(f['class_boot_av_clear'])} clear) and widens the money result to {_jn(f['class_boot_apy_clear'])}; the pick bootstrap is the more conservative for money, so the page reports it.",
            f"Intervals come from 1,000 bootstrap samples that refit the curve each time. A regression check with errors clustered by drafting team gives the same rounds 3-7 position means (`models.txt`), and with draft-class fixed effects and log pick, {', '.join(p for p, v in f['ols_vs_wr_fe'].items() if v[1] > 0)} stay clearly above WR.",
            f"Multiple tests: {len(f['r37_av_holm_clear'])} of 11 AV results and {len(f['r37_apy_holm_clear'])} of 11 money results survive a Holm correction; in the full table {f['grid_cells_clear']} of {f['grid_cells']} cells clear zero against about {0.05 * f['grid_cells']:.0f} expected by chance.",
            "An independent review re-ran the study, checked every number on this page against findings.json, tested robustness, checked the definition of each nflverse column used and web-checked the named players; its corrections are in this version.",
        ],
        next=["Replace AV with a position-neutral value measure (wins above replacement by position) when a public one covers 2006 onward.",
              "Price the surplus in cap dollars: what a late-round starter at each position saves against the veteran market for the same snaps.",
              "Add pre-draft consensus boards, so the test is against where a player was expected to go, not only where he went."],
        files={"surplus_by_position_round.csv": "Every position-round cell for all six outcomes: mean, expected, surplus, 95% interval, n",
               "rounds_3_7_summary.csv": "Rounds 3-7 by position: AV, money, hit rates, snaps, Sharpe ratio, Holm-adjusted p",
               "rounds_3_7_by_position.csv": "Rounds 3-7 by position for each outcome: picks earlier and Sharpe ratio with intervals",
               "robustness_rounds_3_7.csv": "The rounds 3-7 position test (% vs slot) under nine outcomes and samples",
               "pick_value_curve.csv": "The smoothed curve at every pick for each outcome",
               "late_round_picks.csv": "Every round 3-7 pick with its outcomes and AV surplus",
               "models.txt": "Regression output: position means with team-clustered errors, and the fixed-effects check"},
    ),
    "11-turnovers-forced": dict(
        headline=1,
        short="Turnovers Forced",
        tldr=lambda f: [
            f"Takeaways repeat less than the rest of a defense: with the league trend taken out, takeaways per play repeat year to year at r = {f['yoy_r']['to_rate'][0]:.2f} against {f['yoy_r']['epa_noto'][0]:.2f} for EPA allowed without takeaways (gap {f['yoy_r_diff']['epa_noto_minus_to_rate'][0]:.2f}, 95% interval {f['yoy_r_diff']['epa_noto_minus_to_rate'][1]:.2f} to {f['yoy_r_diff']['epa_noto_minus_to_rate'][2]:.2f}), and who recovers a fumble does not repeat at all (r = {f['yoy_r']['fum_rec_share'][0]:.2f}; {f['pairs']} team-season pairs, {f['seasons']}).",
            f"Top-5 takeaway defenses keep {100 * f['top5_excess_retained'][0]:.0f}% of their takeaway edge next year, but whether a takeaway year fools people is {f['fooled_verdict']}: against same-points defenses their points allowed move {f['top5_pa_change_vs_matched'][0]:+.2f} per game (95% interval {f['top5_pa_change_vs_matched'][1]:+.2f} to {f['top5_pa_change_vs_matched'][2]:+.2f}), and my hypothesis predicts {f['top5_gap_predicted_if_fooled']:+.2f}.",
            f"EPA without turnovers predicts next year's points allowed better than takeaways in {f['oos_epa_beats_to_in']} of {len(f['oos_splits'])} out-of-sample splits, by a small margin; a defensive back's interceptions per snap repeat at r = {f['player_yoy']['DB']['ints100'][0]:.2f}, his pass breakups at {f['player_yoy']['DB']['pbu100'][0]:.2f}.",
        ],
        question="Do defenses that force turnovers keep doing it, and does a takeaway-heavy year fool people?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["play-by-play", "franchise bootstrap", "clustered OLS", "out-of-sample", "inconclusive test"],
        hero=("stability.png", "Year-to-year stability of each defensive measure, with each season's league average taken out."),
        figs={2: [("predict_points.png", "How well each measure predicts next season's points allowed.")],
              4: [("top5_regression.png", "Top-5 and bottom-5 takeaway defenses, the year of and the year after."),
                  ("fooled_test.png", "Next-year change in points allowed: top takeaway defenses minus same-season defenses that allowed the same points, against the gap my hypothesis predicts.")],
              5: [("player_interceptions.png", "Year-to-year stability of interceptions and coverage stats for players.")],
              7: [("buy_sell_2026.png", "2026 through the latest completed week: points per game from takeaways against a league-average rate.")]},
        key=lambda f: [
            ("Year-to-year r (league trend out): takeaways per play / INT rate / recovery share", f"{f['yoy_r']['to_rate'][0]:.2f} / {f['yoy_r']['int_rate'][0]:.2f} / {f['yoy_r']['fum_rec_share'][0]:.2f}"),
            ("Year-to-year r: EPA without takeaways / sack or hit rate / points allowed", f"{f['yoy_r']['epa_noto'][0]:.2f} / {f['yoy_r']['press_rate'][0]:.2f} / {f['yoy_r']['pa_pg'][0]:.2f}"),
            ("Next-year points, base out-of-sample RMSE: takeaways / EPA / points allowed", f"{f['oos']['takeaways per 100 plays']['rmse']:.2f} / {f['oos']['EPA allowed, no-takeaway plays']['rmse']:.2f} / {f['oos']['points allowed this year']['rmse']:.2f}"),
            ("Top-5 takeaway edge kept next year (95% interval)", f"{100 * f['top5_excess_retained'][0]:.0f}% ({100 * f['top5_excess_retained'][1]:.0f}% to {100 * f['top5_excess_retained'][2]:.0f}%)"),
            ("Top-5 extra points allowed next year vs same-points defenses / predicted if fooled", f"{f['top5_pa_change_vs_matched'][0]:+.2f} ({f['top5_pa_change_vs_matched'][1]:+.2f} to {f['top5_pa_change_vs_matched'][2]:+.2f}) / {f['top5_gap_predicted_if_fooled']:+.2f}"),
            ("Carry share of points: takeaways / EPA without takeaways", f"{100 * f['carry_share_to_rate'][0]:.0f}% ({100 * f['carry_share_to_rate'][1]:.0f}% to {100 * f['carry_share_to_rate'][2]:.0f}%) / {100 * f['carry_share_epa_noto'][0]:.0f}%"),
            ("DB year-to-year r: INTs per snap / breakups per snap / INTs per target (PFR)", f"{f['player_yoy']['DB']['ints100'][0]:.2f} / {f['player_yoy']['DB']['pbu100'][0]:.2f} / {f['pfr_yoy']['int_rate'][0]:.2f}"),
            (f"{f['current_season']} sell / buy flags (through Week {f['through_week']}; no tested forecast edge)", f"{', '.join(x['team'] for x in f['sell']) or 'none'} / {', '.join(x['team'] for x in f['buy']) or 'none'}"),
        ],
        why=[
            "**Pro personnel and the coaching staff:** a defense's takeaway count is mostly this year's bounces; its success rate, EPA allowed without takeaways and pass rush are what carry, and fumble recoveries carry nothing.",
            "**Front office and free agency:** a big interception year from one defensive back mostly goes away; his pass breakups are the steadier sign of coverage, though they do not predict next year's interceptions.",
            "**Projecting next season:** start from points allowed and EPA without takeaways, not takeaways; whether a takeaway-heavy defense needs extra regression beyond that is not settled by this data.",
        ],
        method_eq=[
            r"Takeaway rate $= 100 \times (\text{INT} + \text{fumbles lost by the offense}) / \text{scrimmage plays}$; recovery share $= \text{defense recoveries} / \text{offense fumbles with a recovering team}$.",
            r"Carry share $= \beta_{\text{next}} / \beta_{\text{same}}$ from $\text{PA}_{t} \text{ or } \text{PA}_{t+1} = \alpha + \beta_1 \text{EPA}^{\text{no TO}}_t + \beta_2 \text{TO rate}_t + \varepsilon$, every term relative to its season's league average.",
            r"Top-5 gap $= \overline{\Delta \text{PA}}_{\text{top 5}} - \overline{\Delta \text{PA}}_{\text{same-season controls within 1 point}}$; predicted gap if fooled $=$ EPA carry share $\times$ points per game the takeaways saved.",
        ],
        validation=lambda f: [
            f"Out of sample in three splits (seasons {f['oos_train']} to {f['oos_test']}, the reverse, and leave one season out): EPA without takeaways beats takeaways in {f['oos_epa_beats_to_in']} of {len(f['oos_splits'])}, and adding takeaways to EPA helps in {f['oos_adding_to_helps_in']}. The in-season version fits weeks 1-{f['split_week']} to weeks {f['split_week'] + 1}+ (points so far: RMSE {f['inseason_oos_rmse']['points allowed so far']:.2f}; takeaways: {f['inseason_oos_rmse']['takeaways per 100 plays']:.2f}; EPA without takeaways: {f['inseason_oos_rmse']['EPA allowed, no-takeaway plays']:.2f}).",
            f"{len(f['top5_robustness'])} versions of the top-5 test (top 3, top 8, match windows of 2 and 3 points, ranking per play, ranking by interception rate, controls from any season) are in `robustness_top5.csv`; the gap runs {min(r['pa_change_vs_matched'][0] for r in f['top5_robustness']):+.2f} to {max(r['pa_change_vs_matched'][0] for r in f['top5_robustness']):+.2f} points per game and {sum(r['pa_change_vs_matched'][1] < 0 < r['pa_change_vs_matched'][2] for r in f['top5_robustness'])} of {len(f['top5_robustness'])} intervals cross zero.",
            f"Within a season, which no league trend can touch, odd-week and even-week halves agree at r = {f['split_half']['to_rate']['split_half_r']:.2f} for takeaway rate, {f['split_half']['int_rate']['split_half_r']:.2f} for interception rate and {f['split_half']['fum_rec_share']['split_half_r']:.2f} for recovery share, against {f['split_half']['epa_noto']['split_half_r']:.2f} for EPA without takeaways: the same order as year to year.",
            f"The player result does not depend on era: defensive backs' interceptions per snap repeat at r = {f['db_ints100_yoy_2018on'][0]:.2f} ({f['db_ints100_yoy_2018on'][1]:.2f} to {f['db_ints100_yoy_2018on'][2]:.2f}) in 2018 onward, the seasons study 07 covers. Study 07's PFR numbers are recomputed here with its own code and match.",
            "The buy/sell rule was fixed before the list was run and back-tested at the same week of every season since 2006; the back-test found no forecast edge, and the page says so.",
            "An independent review re-ran the study and checked every number, column definition and named player. It found that the year-to-year correlations were inflated by the league-wide fall in interceptions (now taken out), that the top-5 test matched controls across seasons (now within the season) and could not tell the two answers apart (now reported as inconclusive, with the predicted effect shown), that a claimed gain from adding takeaways to EPA did not survive other splits (removed), and that special-teams recoveries are outside the takeaway count and one interception leader had been traded (both now stated).",
        ],
        next=["Opponent-adjust takeaway rates for the quarterbacks a defense faced.",
              "Use FTN charting (2022+) for dropped interceptions and tipped balls, so interceptions can be split into the defender's part and the quarterback's.",
              "A more powerful version of the fooled test: points per drive allowed by the defense alone, without return touchdowns, and more seasons as they come."],
        files={"team_season_defense.csv": "Every team-season, 2006 to the last full season: defensive takeaways, recovery share, pass rush, EPA and points allowed",
               "top5_takeaway_seasons.csv": "The top-5 takeaway seasons and the season after",
               "robustness_top5.csv": "The top-5 test under eight versions",
               "backtest_week10_flags.csv": "The buy/sell rule applied at the split week of every past season, with the rest-of-season result",
               "buy_sell_2026.csv": "This season through the latest completed week: every defense, its takeaway points and flag",
               "models.txt": "Regression output, errors clustered by franchise"},
    ),
    "12-backup-qb-value": dict(
        headline=1,
        short="Backup QB Value",
        tldr=lambda f: [
            f"A backup start costs about {abs(f['effect']['margin'][0]):.1f} points of margin, {abs(f['wins_per_start_via_margin']):.2f} wins (95% interval {abs(f['wins_per_start_via_margin_ci'][1]):.2f} to {abs(f['wins_per_start_via_margin_ci'][0]):.2f}), against the same team's starter games ({f['fe_backup_games']:,} backup starts, {f['seasons']}); teams average {f['backup_starts_per_17'][0]:.1f} backup starts a season, so about {abs(f['backup_starts_per_17'][0] * f['wins_per_start_via_margin']):.2f} wins.",
            f"A ${f['pricey_musd']:.0f}M backup over a ${f['cheap_musd']:.0f}M one saves about {f['upgrade']['wins_per_season'][0]:.2f} wins a season (95% interval {f['upgrade']['wins_per_season'][1]:+.3f} to {f['upgrade']['wins_per_season'][2]:+.3f}), worth ${f['upgrade']['value_musd'][0]:.1f}M to ${f['upgrade']['value_musd_league_price']:.1f}M depending on the price per win: my bet that a good backup is underpriced insurance failed.",
            f"A better record helps more than a bigger contract: +0.10 of the backup's career EPA per dropback is worth {f['wins_per_start_per_010_backup_prior'][0]:.3f} wins a start; in {f['current_season']} the most exposed team whose starter has an injury history ({f['spotlight'][0]['team']}) stands to lose about {abs(f['spotlight'][0]['exp_wins_lost_rest']):.2f} wins to backup starts the rest of the way.",
        ],
        question="How many wins does a backup quarterback start cost, and what is a good backup worth in cap dollars?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["play-by-play", "fixed effects", "clustered OLS", "franchise bootstrap", "contract valuation", "hypothesis failed"],
        hero=("two_vs_ten.png", "Expected wins a season saved by a 10-million-dollar backup over a 2-million-dollar one, against what the extra 8 million buys at each price per win."),
        figs={1: [("cost_per_start.png", "Point margin in backup starts against the same team's starter games, under each definition.")],
              2: [("backup_starts.png", "Backup starts per team-season, and by the starter's missed games the year before.")],
              3: [("backup_quality.png", "The drop in team EPA per dropback against the backup's record before the season.")],
              7: [("exposure_2026.png", "Expected wins lost to backup starts for the rest of 2026, teams with their starter in place.")]},
        key=lambda f: [
            ("Point margin per backup start (95% interval)", f"{f['effect']['margin'][0]:+.1f} ({f['effect']['margin'][1]:+.1f} to {f['effect']['margin'][2]:+.1f})"),
            ("Wins per backup start: via margin / via EPA / direct", f"{f['wins_per_start_via_margin']:+.3f} / {f['wins_per_start_via_epa']:+.3f} / {f['wins_per_start_direct']:+.3f}"),
            ("Backup starts per 17 games, all seasons / last ten", f"{f['backup_starts_per_17'][0]:.2f} ({f['backup_starts_per_17'][1]:.2f}-{f['backup_starts_per_17'][2]:.2f}) / {f['backup_starts_per_17_recent']:.2f}"),
            ("Wins per point of margin per game", f"{f['wins_per_point_margin'][0]:.4f}"),
            ("Margin per start per +0.10 backup career EPA per dropback", f"{f['margin_per_010_backup_prior'][0]:+.2f} ({f['margin_per_010_backup_prior'][1]:+.2f} to {f['margin_per_010_backup_prior'][2]:+.2f})"),
            ("Dollars per win: QB market / league-wide (replacement = 3 wins)", f"${f['usd_per_win_qb_market'][0]:.1f}M / ${f['usd_per_win_league_check']['replacement_3_wins']:.1f}M"),
            (f"${f['pricey_musd']:.0f}M vs ${f['cheap_musd']:.0f}M backup: wins a season saved", f"{f['upgrade']['wins_per_season'][0]:+.3f} ({f['upgrade']['wins_per_season'][1]:+.3f} to {f['upgrade']['wins_per_season'][2]:+.3f})"),
            ("Value of those wins: QB market / league-wide price vs the $8M cost", f"${f['upgrade']['value_musd'][0]:.2f}M / ${f['upgrade']['value_musd_league_price']:.2f}M"),
        ],
        why=[
            "**Cap planning:** a backup's expected-win value is small next to his price; a club should not pay for a big backup contract on expected wins alone, and should say so when it does it for other reasons (a contender's leverage, a fragile starter).",
            "**Pro personnel:** shop on the backup's record, not his contract; a better record is worth more per start than extra pay buys.",
            "**Front office and coaching:** backup starts cost an average team a fraction of a win a season; a starter with missed games behind him raises the expected starts, and the team-by-team exposure shows where.",
        ],
        method_eq=[
            r"$y_{g} = \alpha_{\text{team-season}} + \beta\,\text{backup}_g + \gamma\,\text{home}_g + \delta\,\text{opp}_g + \varepsilon_g$, errors clustered by franchise.",
            r"$\text{wins per start} = \beta_{\text{margin}} \times \partial\,\text{win\%}/\partial\,\text{margin per game}$; $\text{points} = \Delta\text{EPA per dropback} \times \text{dropbacks per game}$.",
            r"Value $= E[\text{backup starts}] \times (\text{wins lost}_{\text{cheap}} - \text{wins lost}_{\text{pricey}}) \times \text{dollars per win}$.",
        ],
        validation=lambda f: [
            f"The cost of a start holds in {len(f['robustness'])} versions (final week dropped, starter returned later, starter started half or more, starter listed Out or Doubtful on the injury report, {f['recent_label']}, no opponent control, the closing spread as the control): margin {min(r['margin'] for r in f['robustness']):+.1f} to {max(r['margin'] for r in f['robustness']):+.1f} points a start; {sum(r['margin_hi'] < 0 for r in f['robustness'])} of {len(f['robustness'])} intervals are below zero.",
            f"Three routes from the effect to wins: EPA to points to wins {f['wins_per_start_via_epa']:+.3f}, margin to wins {f['wins_per_start_via_margin']:+.3f}, the win rate directly {f['wins_per_start_direct']:+.3f}.",
            f"Franchise-bootstrap intervals ({1000} samples, every season of a franchise together) match the clustered ones: margin {f['effect_boot']['margin'][0]:+.2f} to {f['effect_boot']['margin'][1]:+.2f}.",
            f"The ${f['pricey_musd']:.0f}M vs ${f['cheap_musd']:.0f}M value under {len(f['upgrade_robustness'])} samples (veteran deals only, final week dropped, starter returned later, last ten seasons, injury-report starts) runs ${min(r['value_musd_league'] for r in f['upgrade_robustness']):.2f}M to ${max(r['value_musd_league'] for r in f['upgrade_robustness']):.2f}M at the league-wide price; {sum(r['value_musd_league'] < f['upgrade']['cost_gap_musd'] for r in f['upgrade_robustness'])} of {len(f['upgrade_robustness'])} are below the ${f['upgrade']['cost_gap_musd']:.0f}M cost.",
            f"The rest-of-season rate used for {f['current_season']} is measured the same way in {f['rest_of_season']['history']['n'] + f['rest_of_season']['no_history']['n']} past team-seasons ({f['rest_of_season']['seasons']}), not taken from full-season averages.",
            f"Every team in the exposure chart was checked against news on {f['news_checked']}; teams now starting someone other than their starter so far are left out.",
            "An independent review re-ran the study and checked every number, column definition and named player. It found that a game the starter left hurt was being read as a missed game (NYJ), that the starter rule could pick a quarterback the team had released (PIT, IND), that the rest-of-season rate counted a fill-in's starter returning as a backup start, that the extension logic in the contract lookup started an extension too early, and that the pay effect's interval crosses zero when franchises are resampled; all are fixed or reported.",
        ],
        next=["Use snap-level participation to find games the starter left hurt, so partial games are split correctly.",
              "Add playoff leverage: weight a backup start by how much the game moves a team's playoff odds.",
              "Price backups on a forecast of their efficiency that adds college and preseason data for quarterbacks with no NFL record."],
        files={"robustness_cost_per_start.csv": "The cost of a backup start under each definition",
               "robustness_two_vs_ten.csv": "The 10-million vs 2-million-dollar backup value under each sample, at both prices per win",
               "team_seasons.csv": "Every team-season: games, backup starts and the starter's missed starts the year before",
               "rest_of_season_history.csv": "Past team-seasons: the game-10 starter (when he was the starter so far), his record, and the remaining games someone else started",
               "exposure_2026.csv": "This season: each team's starter and backup, expected backup starts and wins lost for the rest of the season, with the news note",
               "models.txt": "Regression output, errors clustered by franchise"},
    ),
    "13-metric-stability-atlas": dict(
        short="Metric Stability Atlas",
        tldr=lambda f: [
            f"Offense numbers settle faster than defense numbers: offense EPA per play is half signal after {f['atlas']['off_epa']['k_games']:.1f} games (95% interval {f['atlas']['off_epa']['k_games_ci'][0]:.1f} to {f['atlas']['off_epa']['k_games_ci'][1]:.1f}), defense EPA per play after {f['atlas']['def_epa']['k_games']:.1f} ({f['atlas']['def_epa']['k_games_ci'][0]:.1f} to {f['atlas']['def_epa']['k_games_ci'][1]:.1f}), and {len(f['team_no_majority_by_17'])} of {sum(r['group'] in ('Offense', 'Defense', 'Special teams', 'Team') for r in f['atlas'].values())} team numbers are still less than half signal after a full season.",
            (f"After 8 games, no metric beats point differential at predicting the rest of the season; net EPA per play ties it (r = {f['predict_rest']['res_point_diff']['r_rest_pd']:.2f} vs {f['predict_rest']['net_epa']['r_rest_pd']:.2f}, {f['predict_rest']['_n']} team-seasons), and out of sample it lifts R² only from {f['predict_rest']['_oos_r2_pd_alone']:.3f} to {f['predict_rest']['_oos_r2_pd_epa']:.3f}."
             if not f["predict_beats_pd"] else
             f"After 8 games, {len(f['predict_beats_pd'])} metric(s) beat point differential at predicting the rest of the season ({f['predict_rest']['_n']} team-seasons)."),
            f"A defense's pressure rate is half signal after {f['atlas']['def_pressure_rate']['k_games']:.1f} games, its sack rate after {f['atlas']['def_sack_rate']['k_games']:.1f}; target share settles in {f['atlas']['wr_tgt_share']['k_games']:.1f} games, receiver and rusher efficiency in more than a season. Regressing by these rules beat the raw number out of sample for {f['oos_shrunk_beats_raw']} of {f['oos_metrics']} metrics.",
        ],
        question="Which team and player numbers can a club trust, and after how many games?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["split-half reliability", "regression to the mean", "year-to-year stability", "out-of-sample test", "team bootstrap"],
        hero=("team_atlas.png", "Games until each team number is half signal, with 95% intervals (resampling teams)."),
        figs={3: [("player_atlas.png", "Games of a typical qualified player's volume until each player number is half signal, with 95% intervals.")],
              4: [("within_vs_across.png", "Within-season reliability of a full season against year-to-year r, one dot per metric.")],
              5: [("predict_rest.png", "First 8 games of each team number against point differential per game over the rest of the season."),
                  ("week_curve.png", "How well each number through game N predicts point differential over the rest of the season.")],
              7: [("oos_check.png", "Out of sample: the reliability each metric's k predicts against the slope seen in later seasons.")]},
        tables=lambda f: {2: ["**The team atlas, most to least reliable over a full season.** Regress = how far to pull the number toward the league mean after 4, 8 and 17 games of typical volume.", atlas_table(f, team=True)],
                          3: ["**The player atlas.** Games are a typical qualified player's volume per game.", atlas_table(f, team=False)]},
        key=lambda f: [
            ("Offense EPA/play: games to half signal (95% interval)", f"{f['atlas']['off_epa']['k_games']:.1f} ({f['atlas']['off_epa']['k_games_ci'][0]:.1f} to {f['atlas']['off_epa']['k_games_ci'][1]:.1f})"),
            ("Defense EPA/play allowed: games to half signal", f"{f['atlas']['def_epa']['k_games']:.1f} ({f['atlas']['def_epa']['k_games_ci'][0]:.1f} to {f['atlas']['def_epa']['k_games_ci'][1]:.1f})"),
            ("Offense more reliable than defense, matched pairs", f"{f['off_more_reliable_pairs']} of {len(f['off_vs_def_pairs'])}"),
            ("Defense pressure rate / sack rate: games to half signal", f"{f['atlas']['def_pressure_rate']['k_games']:.1f} / {f['atlas']['def_sack_rate']['k_games']:.1f}"),
            ("Team numbers under half signal after 17 games", f"{len(f['team_no_majority_by_17'])} of {sum(r['group'] in ('Offense', 'Defense', 'Special teams', 'Team') for r in f['atlas'].values())}"),
            ("After 8 games, r with rest-of-season point differential: point differential / net EPA", f"{f['predict_rest']['res_point_diff']['r_rest_pd']:.2f} / {f['predict_rest']['net_epa']['r_rest_pd']:.2f}"),
            ("QB Weeks 1-9 to Weeks 10+ EPA/dropback: r from EPA / from CPOE", f"{f['qb_predict']['qb_epa']['r']:.2f} / {f['qb_predict']['qb_cpoe']['r']:.2f}"),
            ("Regressed beats raw out of sample", f"{f['oos_shrunk_beats_raw']} of {f['oos_metrics']} metrics"),
        ],
        why=[
            "**Self-scouting and game planning:** by Week 5 or 6 an offense's EPA, success rate and pass rate over expected are mostly signal; a defense's are not until late in the season, so a staff should not rebuild a defensive plan on four games.",
            "**Pro personnel, the trade deadline and free agency:** a receiver's target share and a pass rusher's pressure rate are trustworthy after a few games; a receiver's or back's per-touch efficiency is not, even after a full season, so regress it hard (the atlas says how far) before paying for it.",
            "**Front office and ownership:** at midseason, point differential and net EPA per play are the honest read of a team; turnovers forced, fumble recoveries, red-zone and field-goal rates are mostly noise and should not drive personnel moves.",
            "**Analytics staff:** every weekly board can carry the regression constant from this atlas, so a hot month is shown next to what it is likely to be worth. The rule was tested out of sample before it is offered.",
        ],
        method_eq=[
            r"Reliability of $n$ trials: $\rho(n) = \dfrac{n}{n + k}$; from a split-half $r$ on halves of $n_h$ trials, $k = n_h \dfrac{1 - r}{r}$.",
            r"Regressed estimate: $\hat\theta = \mu + \dfrac{n}{n + k}\,(x - \mu)$, so after $n$ trials regress $\dfrac{k}{n + k}$ of the way to the league mean $\mu$.",
            r"Spearman-Brown: doubling a half gives $\rho_{\text{full}} = \dfrac{2r}{1 + r}$, the same as $\rho(2n_h)$ above.",
        ],
        validation=lambda f: [
            f"Random game splits ({f['n_splits']} per metric) and the odd vs even week split agree: the mean gap in r is {f['odd_even_vs_random_mean_abs_gap']:.3f} across the {len(f['atlas'])} metrics.",
            f"Out of sample: k fit on the earlier seasons, tested by forecasting even weeks from odd weeks in the later ones. Regressed beat raw for {f['oos_shrunk_beats_raw']} of {f['oos_metrics']} metrics and the league mean for {f['oos_shrunk_beats_mean']}; predicted reliability vs observed slope r = {f['oos_calibration_r']:.2f}.",
            f"Team prediction is fit on {f['predict_rest']['_train']} and scored on {f['predict_rest']['_test']}; quarterback prediction the same. Out-of-sample R² is reported next to every in-sample r.",
            f"Every r carries a 95% interval that resamples whole teams or players ({f['boot_split']} draws for split-half r, {f['boot_r']:,} for the rest). Seasons are centred before any correlation, so league trends are not counted as signal.",
            "Logic tests on made-up data (`tests/test_stability_atlas.py`) check that the split-half engine recovers a known reliability, that k turns into the right regression share, that splits keep each unit's games whole, that season centring removes a pure trend, and that the out-of-sample test prefers the regressed forecast when the truth is noisy.",
        ],
        next=["Per-pass-rush-snap pressure and yards per route run, if public route and rush counts appear.",
              "Opponent-adjusted versions of the team numbers, to see how much of the defense noise is schedule.",
              "A weekly in-season projection that blends last season (weighted by year-to-year r) with this season (weighted by k)."],
        files={"atlas.csv": "Every metric: split-half r with interval, odd/even r, k in trials and games, regression shares, year-to-year r, out-of-sample check",
               "regression_guide.csv": "k and how far to regress after 4, 8 and 17 games, per metric",
               "predict_rest_of_season.csv": "First-8-game team numbers vs rest-of-season point differential and win %, with out-of-sample R² and next-season r",
               "teams_<season>_regressed.csv": "The season in progress: raw and regressed offense, defense and net EPA per play and point differential, by team"},
    ),
    "14-explosive-plays": dict(
        short="Explosive Plays",
        tldr=lambda f: [
            f"Explosive plays (a run of {f['definition']['run_yards']}+ or a dropback of {f['definition']['dropback_yards']}+ yards) are {100 * f['value']['share_plays_explosive']:.0f}% of plays but carry {100 * f['value']['net_epa_share_expl'][0]:.0f}% of the differences in net EPA per play between teams (95% interval {100 * f['value']['net_epa_share_expl'][1]:.0f}% to {100 * f['value']['net_epa_share_expl'][2]:.0f}%); one more explosive play a game than the opponent is worth {f['value']['points_per_net_explosive'][0]:.2f} points of margin ({f['value']['points_per_net_explosive'][1]:.2f} to {f['value']['points_per_net_explosive'][2]:.2f}).",
            f"The rate is {_ex_skill(f)}: season to season it repeats at r = {f['stability']['off_expl_rate']['yoy_r']:.2f} on offense (EPA on the other plays {f['stability']['off_non_epa']['yoy_r']:.2f}; gap {f['repeat']['off_expl_minus_non_yoy'][0]:+.2f}, 95% interval {f['repeat']['off_expl_minus_non_yoy'][1]:+.2f} to {f['repeat']['off_expl_minus_non_yoy'][2]:+.2f}) and {f['stability']['def_expl_rate']['yoy_r']:.2f} on defense ({f['stability']['def_non_epa']['yoy_r']:.2f}), so my bet that it is mostly luck {'held' if f['repeat']['off_expl_minus_non_yoy'][2] < 0 and f['repeat']['def_expl_minus_non_yoy'][2] < 0 else 'failed'}.",
            (f"The forecasting half of my bet held: out of sample (fit {f['train']}, tested {f['test']}), adding explosive rate to EPA per play changes next season's offense R² by {f['predict']['off']['add_expl_to_epa']['delta'][0]:+.3f} (95% interval {f['predict']['off']['add_expl_to_epa']['delta'][1]:+.3f} to {f['predict']['off']['add_expl_to_epa']['delta'][2]:+.3f}) and net R² by {f['predict']['net']['add_expl_to_epa']['delta'][0]:+.3f}, so it adds nothing a club can use.".replace("-0.000", "0.000")
             if all(f['predict'][s]['add_expl_to_epa']['delta'][1] <= 0 for s in ('off', 'def', 'net')) else
             f"Out of sample (fit {f['train']}, tested {f['test']}), adding explosive rate to EPA per play changes next season's offense R² by {f['predict']['off']['add_expl_to_epa']['delta'][0]:+.3f} and net R² by {f['predict']['net']['add_expl_to_epa']['delta'][0]:+.3f}; the forecasting half of my bet failed."),
        ],
        question="Are explosive plays a skill or luck, and what is one worth?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["play-by-play", "split-half reliability", "year-to-year stability", "variance decomposition", "out-of-sample test", "team bootstrap"],
        hero=("value_share.png", "Share of the differences between teams in EPA per play and point differential that explosive plays carry, with 95% intervals."),
        figs={3: [("repeatability.png", "Split-half and year-to-year r for explosive rate, EPA on the other plays and their parts, offense and defense, with 95% intervals.")],
              6: [("out_of_sample.png", "Change in out-of-sample R² from adding explosive rate to EPA per play, next season and rest of season.")],
              7: [("offenses_2026.png", "2026 offenses: explosive-play rate against EPA per play on the other plays.")]},
        tables=lambda f: {3: ["**Repeatability, offense and defense.** k = games of typical volume until the number is half signal; intervals resample teams.", explosive_table(f)]},
        key=lambda f: [
            ("Share of plays that are explosive", f"{100 * f['value']['share_plays_explosive']:.1f}%"),
            ("Share of net EPA/play differences carried by explosive plays (95% interval)", f"{100 * f['value']['net_epa_share_expl'][0]:.0f}% ({100 * f['value']['net_epa_share_expl'][1]:.0f}% to {100 * f['value']['net_epa_share_expl'][2]:.0f}%)"),
            ("Points of margin per game per net explosive play per game", f"{f['value']['points_per_net_explosive'][0]:.2f} ({f['value']['points_per_net_explosive'][1]:.2f} to {f['value']['points_per_net_explosive'][2]:.2f})"),
            ("Offense year-to-year r: explosive rate / EPA on other plays", f"{f['stability']['off_expl_rate']['yoy_r']:.2f} / {f['stability']['off_non_epa']['yoy_r']:.2f}"),
            ("Defense year-to-year r: explosive rate allowed / EPA on other plays", f"{f['stability']['def_expl_rate']['yoy_r']:.2f} / {f['stability']['def_non_epa']['yoy_r']:.2f}"),
            ("Explosive rate beyond efficiency, year-to-year r (offense / defense)", f"{f['repeat']['off_resid_yoy'][0]:.2f} / {f['repeat']['def_resid_yoy'][0]:.2f}"),
            ("Next-season offense R² out of sample: EPA / EPA + explosive rate", f"{f['predict']['off']['r2_epa']:.3f} / {f['predict']['off']['r2_epa_expl']:.3f}"),
            ("Next-season net R² out of sample: EPA / EPA + explosive rate", f"{f['predict']['net']['r2_epa']:.3f} / {f['predict']['net']['r2_epa_expl']:.3f}"),
        ],
        why=[
            "**Offensive coordinator and game planning:** explosive plays carry a real share of the gap between offenses, but a team's explosive rate carries over only partly, so the weekly plan should be built on efficiency on the other plays and treat a hot or cold month of big plays as mostly sample. An explosive run game allowed by an opponent is a steadier target than explosive passes allowed, which are close to noise within a season.",
            "**Pro personnel and free agency:** the size of each big play does not repeat and the rate only partly does, so one season of long gains deserves heavy regression before it is paid for; the part of explosiveness that repeats beyond efficiency is the part worth scouting on film. This study is team-level, so for a single player it is a prior until the player version is built.",
            "**Pro scouting and advance reports:** describe an opponent's big-play profile, but forecast it with its EPA per play; out of sample, explosive rate adds nothing to EPA per play for next season or the rest of this one.",
            "**Front office:** a net explosive play a game is worth real margin (the key numbers above), but a one-season jump in big plays that is not backed by better efficiency on the other plays is the kind of improvement that tends to fade.",
        ],
        method_eq=[
            r"$\text{EPA/play} = \dfrac{\sum_{\text{explosive}} \text{EPA}}{N} + \dfrac{\sum_{\text{other}} \text{EPA}}{N}$; share carried by explosive plays $= \dfrac{\operatorname{cov}(x_{\text{expl}}, x_{\text{total}})}{\operatorname{var}(x_{\text{total}})}$.",
            r"$\text{margin per game} = \alpha + \beta_1\,\text{net explosive plays per game} + \beta_2\,\text{net EPA/play on other plays} + \varepsilon$.",
            r"$\Delta R^2_{\text{oos}} = R^2_{\text{test}}(\text{EPA} + \text{explosive rate}) - R^2_{\text{test}}(\text{EPA})$, fit on 2018-2022, scored on 2023-2025 outcomes.",
        ],
        validation=lambda f: [
            f"Four other cut-offs (run 12+ and dropback 25+, run 15+ and dropback 25+, any play 20+, any play 15+): offense explosive rate repeats less than offense EPA on the other plays under {f['robust_off_expl_below_non']} of {len(f['robustness_defs'])} definitions and defense under {f['robust_def_expl_below_non']} of {len(f['robustness_defs'])}; the share of net EPA differences carried by explosive plays runs {100 * f['robust_net_share_range'][0]:.0f}% to {100 * f['robust_net_share_range'][1]:.0f}%; the out-of-sample gain for offense runs {f['robust_off_gain_range'][0]:+.3f} to {f['robust_off_gain_range'][1]:+.3f}, and {'no definition gives an interval above zero' if f['robust_off_gain_ci_above_zero'] == 0 else str(f['robust_off_gain_ci_above_zero']) + ' of ' + str(len(f['robustness_defs'])) + ' give an interval above zero'}.".replace("-0.000", "0.000"),
            f"Leaving out each outcome season in turn ({f['seasons']}, fit on the rest), next-season offense R² is {f['predict']['off']['loso_r2_epa']:.3f} from EPA and {f['predict']['off']['loso_r2_epa_expl']:.3f} with explosive rate added; net {f['predict']['net']['loso_r2_epa']:.3f} and {f['predict']['net']['loso_r2_epa_expl']:.3f}. This version lets later seasons predict earlier ones, so it is a check, not the test.",
            f"Within a season, the same test from games 1-{f['early_games']} to games {f['early_games'] + 1} on ({f['within']['off']['n_test']} test team-seasons): offense gain {f['within']['off']['add_expl_to_epa']['delta'][0]:+.3f} ({f['within']['off']['add_expl_to_epa']['delta'][1]:+.3f} to {f['within']['off']['add_expl_to_epa']['delta'][2]:+.3f}), defense {f['within']['def']['add_expl_to_epa']['delta'][0]:+.3f} ({f['within']['def']['add_expl_to_epa']['delta'][1]:+.3f} to {f['within']['def']['add_expl_to_epa']['delta'][2]:+.3f}).",
            f"Random game splits and the odd vs even week split agree: offense explosive rate {f['stability']['off_expl_rate']['split_half_r']:.2f} vs {f['stability']['off_expl_rate']['odd_even_r']:.2f}, defense {f['stability']['def_expl_rate']['split_half_r']:.2f} vs {f['stability']['def_expl_rate']['odd_even_r']:.2f}.",
            f"Every interval resamples whole franchises ({f['boot']:,} draws); the out-of-sample interval refits the model on every draw, so it carries the training uncertainty too.",
            "Logic tests on made-up data (`tests/test_explosive_plays.py`) check the explosive flag at its cut-offs, that the two EPA parts add up to the total, that the variance and Pratt shares add up, that a planted repeatable rate is found and a random one is not, and that the out-of-sample test credits a predictor that carries real signal and not one that is noise.",
        ],
        next=["Credit explosive plays to players (receiver, quarterback, back, play-caller) to see whose big-play ability carries over when he changes teams.",
              "Adjust for opponents, to separate a defense's explosive plays allowed from its schedule.",
              "Define explosive plays by EPA or success over expected instead of yards, and test whether that version repeats better."],
        files={"repeatability.csv": "Every side and metric: split-half r with interval, odd/even r, k in plays and games, year-to-year r with interval",
               "team_seasons.csv": "Every team-season: EPA per play, explosive rate, EPA on the other plays, the two EPA parts, point differential",
               "prediction.csv": "Out-of-sample R² of each next-season model, offense, defense and net",
               "robustness_definitions.csv": "The headline tests under four other explosive cut-offs",
               "teams_<season>.csv": "The season in progress: each team's explosive rate and EPA on the other plays, raw and regressed, offense and defense"},
    ),
    "15-third-down-luck": dict(
        short="Third Downs and the Red Zone",
        tldr=lambda f: [
            f"Third downs over expected are {f['third_label']}: a team's split-half r is {f['stability']['third_oe']['split_half_r']:.2f} (95% interval {f['stability']['third_oe']['split_half_ci'][0]:.2f} to {f['stability']['third_oe']['split_half_ci'][1]:.2f}) and year to year {f['stability']['third_oe']['yoy_r']:.2f}, so a full season is {100 * f['stability']['third_oe']['rel_17']:.0f}% signal; red-zone TD rate over expected is {f['rz_label']} (split-half {f['stability']['rz_oe']['split_half_r']:.2f}, a full season {100 * f['stability']['rz_oe']['rel_17']:.0f}% signal), so {_tdl_prior_meta(f)}.",
            f"A first-half third-down edge is not a bill that comes due: with early-down offense held fixed it predicts the second half's third downs and EPA per play, and with point differential held fixed each +5 conversions per 100 attempts goes with {100 * 0.05 * f['predict']['win2']['coef']['t3_1c'][0]:+.1f} points of second-half win % ({100 * 0.05 * f['predict']['win2']['coef']['t3_1c'][1]:+.1f} to {100 * 0.05 * f['predict']['win2']['coef']['t3_1c'][2]:+.1f}); the red-zone edge predicts nothing.",
            f"{f['current_season']} through Week {f['through_week']}: {', '.join(r['team'] for r in f['current']['fall_back'])} are running furthest above expectation and most likely to fall back; regressed, their edges shrink from {min(r['pts_pg_obs'] for r in f['current']['fall_back']):+.1f} to {max(r['pts_pg_obs'] for r in f['current']['fall_back']):+.1f} points a game to {min(r['pts_pg_reg'] for r in f['current']['fall_back']):+.1f} to {max(r['pts_pg_reg'] for r in f['current']['fall_back']):+.1f}, with intervals that reach zero.",
        ],
        question="Is beating expectation on third downs and in the red zone a skill a team keeps, or luck that fades?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["logistic model", "calibration", "split-half reliability", "empirical Bayes", "out-of-sample test", "franchise bootstrap"],
        hero=("repeatability.png", "Within-season (split-half) and year-to-year correlation of each third-down and red-zone number, with 95% intervals resampling franchises."),
        figs={1: [("third_down_calibration.png", "Third-down model on the held-out seasons: predicted against observed by decile, with the yards-to-go-only baseline.")],
              2: [("red_zone_start.png", "Red-zone touchdown rate by the trip's start yard line, observed and modeled.")],
              5: [("halves.png", "First 8 games against the rest of the season, third downs and red zone over expected.")],
              8: [("teams_2026.png", "Every team this season: third-down and red-zone points over expected per game so far and regressed, with 95% intervals, alphabetical.")]},
        key=lambda f: [
            ("Third-down model Brier, held out: full / yards to go only / league rate", f"{f['third_model']['brier_full']:.4f} / {f['third_model']['brier_ytg']:.4f} / {f['third_model']['brier_const']:.4f}"),
            ("Third downs over expected: split-half r (95% interval)", f"{f['stability']['third_oe']['split_half_r']:.2f} ({f['stability']['third_oe']['split_half_ci'][0]:.2f} to {f['stability']['third_oe']['split_half_ci'][1]:.2f})"),
            ("Third downs over expected: year-to-year r", f"{f['stability']['third_oe']['yoy_r']:.2f} ({f['stability']['third_oe']['yoy_ci'][0]:.2f} to {f['stability']['third_oe']['yoy_ci'][1]:.2f})"),
            ("Red-zone TD rate over expected: split-half r", f"{f['stability']['rz_oe']['split_half_r']:.2f} ({f['stability']['rz_oe']['split_half_ci'][0]:.2f} to {f['stability']['rz_oe']['split_half_ci'][1]:.2f})"),
            ("Red-zone TD rate over expected: year-to-year r", f"{f['stability']['rz_oe']['yoy_r']:.2f} ({f['stability']['rz_oe']['yoy_ci'][0]:.2f} to {f['stability']['rz_oe']['yoy_ci'][1]:.2f})"),
            ("Games to half signal: third downs / red zone", f"{f['stability']['third_oe']['k_games']:.0f} / {f['stability']['rz_oe']['k_games']:.0f}"),
            ("Signal in a full season: third downs / red zone", f"{100 * f['stability']['third_oe']['rel_17']:.0f}% / {100 * f['stability']['rz_oe']['rel_17']:.0f}%"),
            ("Value: third-down conversion (EPA) / red-zone TD over other trips (points)", f"{f['value_conversion_epa']:.2f} / {f['value_rz_td_points']:.2f}"),
        ],
        why=[
            "**Pro scouting:** when an opponent's third-down rate is high, check it against expectation; about half of a season's edge is real, so prepare for a good third-down offense, but a red-zone touchdown streak is mostly bounces and should not change the goal-line plan by itself.",
            "**Coaches' self-scout:** a red-zone slump over a few games says little about the red-zone package; third downs over expected say more, and early-down efficiency (which sets the distance) says the most.",
            "**Front office evaluation:** at midseason, regress a team's record for its red-zone results before judging the roster or the staff; a third-down edge carries into the second half and should be credited, not discounted as luck.",
        ],
        method_eq=[
            r"$P(\text{convert}) = \sigma(\beta^\top x)$, $x$ = distance, field position, score, quarter, clock, pass rate; $\text{over expected} = \frac{1}{n}\sum_i (y_i - \hat p_i)$.",
            r"From a split-half $r$ on halves of $n_h$ attempts, $k = n_h\,\dfrac{1 - r}{r}$; after $n$ attempts the regressed edge is $\dfrac{n}{n + k}\,x$.",
            r"Interval on the true edge: $\pm 1.96\,\sqrt{\tau^2 \left(1 - \tfrac{n}{n + k}\right)}$, with $\tau^2 = r \cdot \mathrm{Var}(\text{half})$.",
        ],
        validation=lambda f: [
            f"Third-down model fit on {f['model_train']} and scored on {f['third_model']['test_n']:,} third downs in {f['model_test']}: Brier {f['third_model']['brier_full']:.4f}, log loss {f['third_model']['logloss_full']:.4f} (yards to go only {f['third_model']['logloss_ytg']:.4f}, league rate {f['third_model']['logloss_const']:.4f}); calibration intercept {f['third_model']['cal_intercept']:+.3f}, slope {f['third_model']['cal_slope']:.3f}.",
            f"Red-zone model fit on {f['model_train']}, scored on {f['rz_model']['test_n']:,} trips in {f['model_test']}: Brier {f['rz_model']['brier']:.4f} against {f['rz_model']['brier_const']:.4f} for the league rate.",
            f"Random game splits and odd vs even weeks agree: third downs {f['stability']['third_oe']['split_half_r']:.2f} vs {f['stability']['third_oe']['odd_even_r']:.2f}, red zone {f['stability']['rz_oe']['split_half_r']:.2f} vs {f['stability']['rz_oe']['odd_even_r']:.2f}. The 2022-25 odd vs even numbers ({f['stability']['third_oe']['odd_even_2022_r']:.2f} and {f['stability']['rz_oe']['odd_even_2022_r']:.2f}) reproduce my weekly database's.",
            f"Signal share from a second route: the season-level spread of third downs over expected is {100 * f['third_season_sd']:.1f} per 100 against {100 * f['third_noise_sd']:.1f} from chance alone, {100 * f['third_signal_share_season']:.0f}% signal; red zone {100 * f['rz_season_sd']:.1f} against {100 * f['rz_noise_sd']:.1f}, {100 * f['rz_signal_share_season']:.0f}%. Both match the split-half figures.",
            f"Empirical Bayes tested out of sample: k fit on {f['eb_train']}, used on {f['eb_test']} ({f['halves_test_n']} team-seasons) to forecast games {f['early_games'] + 1} on; the slope seen ({f['eb_forecast']['third_oe']['obs_slope']:.2f} third downs, {f['eb_forecast']['rz_oe']['obs_slope']:.2f} red zone) against the reliability predicted ({f['eb_forecast']['third_oe']['mean_reliability']:.2f} and {f['eb_forecast']['rz_oe']['mean_reliability']:.2f}).",
            "Logic tests on made-up data (`tests/test_third_down_luck.py`) check that the split-half engine recovers a known reliability and finds none in pure noise, that splits keep games whole, that the regressed estimate and its interval follow k, that the Brier and calibration helpers score a known model correctly, and that the saved findings are consistent with each other.",
        ],
        next=["Add an opponent term to the third-down model (the defense's third downs over expected allowed, regressed) and a red-zone expectation by down and distance at each snap.",
              "Split third downs by pass and run and by distance band to see where the repeatable part lives.",
              "Price a conversion by its own EPA swing instead of the league average, and carry the regressed edges into a weekly win projection."],
        files={"stability.csv": "Every number: split-half r (random and odd/even, all seasons and 2022-25), year-to-year r, k in attempts and games, full-season signal share",
               "team_seasons.csv": "Every team-season 2006-2025: third downs and red zone over expected and raw, offense and defense, with volumes",
               "team_games.csv": "Every team-game: third-down attempts, conversions and expected; red-zone trips, touchdowns and expected; EPA; result",
               "halves.csv": "Every team-season split into games 1-8 and the rest: the over-expected numbers, EPA per play and win %",
               "third_down_calibration.csv": "Held-out calibration by decile, full model and yards to go only",
               "red_zone_calibration.csv": "Held-out red-zone calibration in five bins",
               "red_zone_by_start.csv": "Trips, touchdown rate and modeled chance by start yard line",
               "teams_<season>.csv": "The season in progress: every team's observed and regressed third-down and red-zone edges with intervals, in points per game"},
    ),
    "16-two-point-decisions": dict(
        short="Two-Point Decisions",
        tldr=lambda f: [
            ("Inconclusive: study 02's win-probability model is not precise enough at one-point steps to grade try calls. "
             if not f["hypothesis_testable"] else "")
            + f"It charges {f['charged_calls']:,} calls since {f['seasons'][:4]}, {_pct(f['share_lost_from_kicking'])} of the points for kicking, but {_pct(f['bench']['charged_bench_under_quarter_point'])} of all the points it charges sit on calls a smooth benchmark puts under a quarter of a point, "
            f"so my bet that coaches kick too often is {'untested' if not f['hypothesis_testable'] else 'tested'} and the team card (odd vs even weeks r = {f['card_split_half_r'][0]:.2f}, {f['card_split_half_r'][1]:.2f} to {f['card_split_half_r'][2]:.2f}) does not rank anyone.",
            f"The rates are solid: a two-point try converts {_pct(f['two_rate'][0], 1)} of the time (95% interval {_pct(f['two_rate'][1], 1)} to {_pct(f['two_rate'][2], 1)}, {f['two_n']:,} tries since 2015), with no measurable difference by era (p = {f['two_era_chi2_p']:.2f}) or team (p = {f['two_by_team']['chi2_p']:.2f}). "
            f"Held out on {f['holdout']['test']} it converted {_pct(f['holdout']['two']['test_rate'][0], 1)} against {_pct(f['holdout']['two']['train_rate'], 1)} predicted; extra points are made {_pct(f['pat_rate'][0], 1)} of the time and the distance-and-roof model only ties the league rate and loses to a plain distance table.",
            f"Late in games the model's one-point steps {'miss' if abs((f['late_steps']['-1'][4] - f['late_steps']['-2'][4]) - (f['late_steps']['-1'][1] - f['late_steps']['-2'][1])) > 0.03 else 'match'} real win rates (down 2 to down 1 it adds {100 * (f['late_steps']['-1'][4] - f['late_steps']['-2'][4]):.0f} points, the data {100 * (f['late_steps']['-1'][1] - f['late_steps']['-2'][1]):.1f}), and the data alone are too thin to settle those spots. "
            "The fix is a win-probability model built to be smooth in score; until then, only the call-sheet cells where both models agree are worth carrying.",
        ],
        question="After a touchdown, when should a team go for two, and who loses win probability by getting it wrong?",
        seasons=lambda f: f["rate_seasons"],
        tags=["win probability", "decision analysis", "game bootstrap", "Wilson intervals", "out-of-sample test"],
        hero=("call_sheet.png", "Go for two (green) or kick (orange) by score margin and minutes left in the fourth quarter, even teams; a letter only where 95% of refits and the smooth benchmark pick the same side."),
        figs={1: [("rates_by_season.png", "Two-point and extra-point success by season, with 95% Wilson intervals."),
                  ("two_point_by_team.png", "Each team's two-point rate against its number of tries; the shaded band is where 95% of teams would land if all had the league rate.")],
              3: [("holdout_rates.png", "Both success-rate models on 2024 on, fit on 2015-2023: predicted against actual with 95% intervals.")],
              8: [("compliance.png", "How often teams went for two in the model's clear go-for-two spots and in its clear kick spots, by season.")],
              11: [("team_card.png", "Win-probability points the model charged per game on try calls, this season, with 90% intervals.")]},
        tables=lambda f: {6: ["**The late-game steps.** Team with the ball, first and ten between its own 15 and 40, 1 to 5 minutes left, 2006-" + str(f["current_season"] - 1) + ". Real win rate with a 95% Wilson interval against the model's average.\n\n"
                               + "| Margin of the team with the ball | Plays | Won | 95% interval | Model |\n|---|---|---|---|---|\n"
                               + "\n".join(f"| {int(k):+d} | {v[0]:,} | {_pct(v[1], 1)} | {_pct(v[2], 1)} to {_pct(v[3], 1)} | {_pct(v[4], 1)} |" for k, v in sorted(f["late_steps"].items(), key=lambda x: int(x[0])))],
                          11: ["**The costliest try calls of " + str(f["card_season"]) + " by the model.** Score is the scoring team's score after the touchdown, before the try. Refit range: 5th to 95th percentile of the miss across the refits. Benchmark: the same miss under the smooth benchmark (0.00 means the benchmark says the call was the better one).\n\n"
                               + "| Week | Game | Team | Quarter, clock | Score | Call | Model says | WP points charged | Refit range | Benchmark | Try made |\n|---|---|---|---|---|---|---|---|---|---|---|\n"
                               + "\n".join(f"| {c['week']} | {c['game']} | {c['team']} | Q{c['qtr']}, {c['clock']} | {c['score']} | {'Kick' if c['choice'] == 'kick' else 'Two'} | "
                                           f"{'Kick' if c['rec'] == 'kick' else 'Two'} | {c['wp_lost']:.2f} | {c['refit_range'][0]:.2f} to {c['refit_range'][1]:.2f} | {c['bench_gap']:.2f} | {'yes' if c['made'] else 'no'} |" for c in f["costliest"]),
                               ("**Charged by both the model and the benchmark, " + str(f["card_season"]) + ".**\n\n"
                                + "| Week | Game | Team | Quarter, clock | Score | Call | Model says | WP points (model) | Benchmark | Try made |\n|---|---|---|---|---|---|---|---|---|---|\n"
                                + "\n".join(f"| {c['week']} | {c['game']} | {c['team']} | Q{c['qtr']}, {c['clock']} | {c['score']} | {'Kick' if c['choice'] == 'kick' else 'Two'} | "
                                            f"{'Kick' if c['rec'] == 'kick' else 'Two'} | {c['wp_lost']:.2f} | {c['bench_gap']:.2f} | {'yes' if c['made'] else 'no'} |" for c in f["costliest_agreed"]))
                               if f["costliest_agreed"] else "No " + str(f["card_season"]) + " call is charged by both the model and the benchmark."]},
        key=lambda f: [
            ("Two-point conversion rate since 2015 (95% interval)", f"{_pct(f['two_rate'][0], 1)} ({_pct(f['two_rate'][1], 1)} to {_pct(f['two_rate'][2], 1)})"),
            ("Extra-point make rate since 2015 (95% interval)", f"{_pct(f['pat_rate'][0], 1)} ({_pct(f['pat_rate'][1], 1)} to {_pct(f['pat_rate'][2], 1)})"),
            ("Two-point rate differs by era / by team (p)", f"{f['two_era_chi2_p']:.2f} / {f['two_by_team']['chi2_p']:.2f}"),
            (f"Two-point rate held out, {f['holdout']['test']} (predicted)", f"{_pct(f['holdout']['two']['test_rate'][0], 1)} ({_pct(f['holdout']['two']['train_rate'], 1)})"),
            ("Extra points held out: made (predicted)", f"{_pct(f['holdout']['pat']['actual'], 1)} ({_pct(f['holdout']['pat']['predicted'], 1)})"),
            ("Tries scored, regulation", f"{f['n_tries']:,}"),
            ("Charged calls: kicks / two-point tries", f"{f['charged_kicked']:,} / {f['charged_went']:,}"),
            ("Share of charged win probability from kicking (model)", _pct(f["share_lost_from_kicking"])),
            ("Charged points on calls the benchmark puts under 0.25 points", _pct(f["bench"]["charged_bench_under_quarter_point"])),
            ("Calls charged by both the model and the benchmark", f"{f['bench']['agreed_calls']:,}"),
            ("Median standard error of the go-for-two margin (WP points)", f"{f['median_two_boost_se']:.2f}"),
            ("Team card, odd vs even weeks r (95% interval)", f"{f['card_split_half_r'][0]:.2f} ({f['card_split_half_r'][1]:.2f} to {f['card_split_half_r'][2]:.2f})"),
            ("Team card, year-to-year r", f"{f['card_yoy_r'][0]:.2f} ({f['card_yoy_r'][1]:.2f} to {f['card_yoy_r'][2]:.2f})"),
        ],
        why=[
            "**Head coach's call sheet and game management:** the call sheet (hero figure, `call_sheet.csv`) is the two-point chart a coach carries, with a letter only where two different win-probability models agree; blank cells are coin flips where the staff's read of the matchup should decide.",
            "**Post-game review:** every try graded against the better option and charged only when the miss survives the refits. This study shows why a review should also check the grade against a second model before blaming a call: most of what one model charges here is the model.",
            "**Analytics staff:** the two-point rate (one league number, no team or era effect) and the extra-point rate are ready to use; the win-probability model needs to be smooth in score before it grades tries, and finding 6 is the test it has to pass.",
            "**Front office:** the team card does not repeat and is built on the model's steps, so it is not a basis for judging a head coach.",
        ],
        method_eq=[
            r"$\text{WP}_{\text{kick}} = P(\text{make})\cdot \text{WP}(+1) + \big(1 - P(\text{make})\big)\cdot \text{WP}(+0)$",
            r"$\text{WP}_{\text{two}} = P(\text{convert})\cdot \text{WP}(+2) + \big(1 - P(\text{convert})\big)\cdot \text{WP}(+0)$, where $\text{WP}(+k) = 1 - \text{WP}_{\text{opponent}}(\text{kickoff start, margin} -(d + k))$",
            r"Go for two when $P(\text{convert}) > P(\text{make})\,\dfrac{\text{WP}(+1) - \text{WP}(+0)}{\text{WP}(+2) - \text{WP}(+0)}$. A call is charged $|\text{WP}_{\text{two}} - \text{WP}_{\text{kick}}|$ only when that gap is at least 1 point and its 5th percentile across refits is above zero.",
        ],
        validation=lambda f: [
            f"Win-probability model: study 02's code and settings; trained through 2023 it scores Brier {f['wp']['brier_ours']:.4f} on {f['wp']['test_plays']:,} plays of 2024-25 (nflfastR {f['wp']['brier_nflfastR']:.4f}).",
            f"The model's value of the try's points is checked against made and missed tries (finding 4): for extra points the model's value minus the real gap is {100 * f['point_value']['production']['kick']['overstatement'][0]:+.1f} points ({100 * f['point_value']['production']['kick']['overstatement'][1]:+.1f} to {100 * f['point_value']['production']['kick']['overstatement'][2]:+.1f}).",
            f"Both success-rate models are fit on {f['holdout']['train']} and scored on {f['holdout']['test']} with Brier score and log loss against baselines, 95% intervals from resampling games (finding 3); calibration by distance and roof is in `holdout_pat_calibration.csv`.",
            f"A bot built from the training-season rates rescored every {f['holdout']['test']} try (finding 10): {_pct(f['holdout']['flips']['rates'][0], 1)} of recommendations change; with the win-probability model also held out, {_pct(f['holdout']['flips']['rates_and_wp'][0], 1)}.",
            f"Model-form check (findings 5 and 6): every try rescored with a smooth benchmark, and the model's late-game one-point steps compared with real win rates. " + ("The model fails it: most of what it charges, the benchmark does not." if not f["hypothesis_testable"] else "The benchmark confirms most of what the model charges."),
            f"The win-probability model and both rates are refit on {f['n_boot']} resamples of games; a call is charged only when its miss holds in 95% of them. The charged count at 0.5, 1 and 2-point lines and with the refit average as the point estimate are reported.",
            f"The team card is tested for repeatability before it is read: odd vs even weeks r = {f['card_split_half_r'][0]:.2f}, year to year r = {f['card_yoy_r'][0]:.2f}, with 95% intervals from resampling teams.",
            "Logic tests on made-up data (`tests/test_two_point_decisions.py`) check the try arithmetic against a closed-form model, the break-even rate, the grading rule, the one-try-per-touchdown rule, the extra-point model, the rate tests and the benchmark.",
        ],
        next=["A win-probability model built to be smooth in score (more trees with a smaller learning rate, or a score term fit outside the trees), tested on the late-game steps in finding 6 before it grades a single try.",
              "Team inputs: a club's own two-point success by play call and its kicker's make rate, shrunk toward the league.",
              "Overtime tries and the end of the first half."],
        files={"tries_scored.parquet": "Every try after a touchdown since 2018 with WP for each option, the margin, its refit standard error, the charge and the benchmark's margin",
               "costliest_calls_current_season.csv": "The current season's ten costliest charged calls by the model, with the benchmark's view",
               "team_card.csv": "WP points lost per game by team and season, with 90% intervals",
               "compliance_by_season.csv": "Clear go-for-two and clear kick spots by season and how often teams went for two, with Wilson intervals",
               "call_sheet.csv": "The call sheet: go-for-two margin by score and minutes left, with the refit range and the benchmark's margin",
               "rates_by_season.csv": "Two-point and extra-point success by season with Wilson intervals",
               "two_point_by_team.csv": "Two-point tries and conversions by team over the full seasons graded",
               "holdout_pat_calibration.csv": "Held-out extra points: predicted against made by distance and roof, with counts",
               "holdout_tries.parquet": "Every test-season try with the production and the training-seasons-only recommendation"},
    ),
    "17-short-yardage": dict(
        headline=0,
        short="Short Yardage",
        tldr=lambda f: [
            f"On 3rd and 4th down with 1-2 yards to go, a quarterback sneak converts {_pct(f['adjusted']['sneak'][0])} in the same situations where a non-QB run converts {_pct(f['adjusted']['run'][0])} and a pass {_pct(f['adjusted']['pass'][0])}: an edge of {100 * f['sneak_minus_run'][0]:+.1f} points over the run (95% interval {100 * f['sneak_minus_run'][1]:+.1f} to {100 * f['sneak_minus_run'][2]:+.1f}), {f['n_by_kind']['sneak']:,} sneaks, {f['seasons']}.",
            (f"The Eagles' sneak converts {_pct(f['eagles']['push_era']['phi_rate'], 1)} since {f['push_from']} against {_pct(f['eagles']['push_era']['other_rate'], 1)} for other teams' sneaks, {100 * f['eagles']['push_era']['diff_adjusted'][0]:+.1f} points adjusted (95% interval {100 * f['eagles']['push_era']['diff_adjusted'][1]:+.1f} to {100 * f['eagles']['push_era']['diff_adjusted'][2]:+.1f}, permutation p = {f['eagles']['push_era']['perm_p']:.2f})"
             + (": my bet on an Eagles edge failed, and team sneak rates show no sign of repeating year to year (r = " + f"{f['stability']['yoy_r'][0]:+.2f}, 95% interval {f['stability']['yoy_r'][1]:+.2f} to {f['stability']['yoy_r'][2]:+.2f})." if f['eagles']['push_era']['perm_p'] >= 0.05 else ".")),
            f"Their edge was volume: a sneak on most of their 3rd/4th-and-1 plays, {f['value_basis']['phi_sneaks_per_game']:.2f} a game, which at the league sneak's edge is worth {f['value']['league_sneak_vs_run']['wins_per_season']:.2f} wins (95% interval {f['value']['league_sneak_vs_run']['wins_per_season_ci'][0]:.2f} to {f['value']['league_sneak_vs_run']['wins_per_season_ci'][1]:.2f}) and {f['value']['league_sneak_vs_run']['points_per_season']:.0f} points a season. The push sneak is legal in {f['current_season']} (a 2025 ban failed {f['rule_status']['vote_2025_for']}-{f['rule_status']['vote_2025_against']}, {f['rule_status']['votes_needed']} needed; no 2026 proposal; checked {f['rule_status']['checked']}).",
        ],
        question="What is a quarterback sneak worth on 3rd and 4th and short, and is the Eagles' push sneak better than everyone else's?",
        seasons=lambda f: f["seasons"],
        tags=["play-by-play", "standardized logit", "game bootstrap", "permutation test", "win probability", "hypothesis failed"],
        hero=("conversion_by_play_type.png", "Conversion on 3rd and 4th down with 1 and 2 yards to go, by play type, with 95% intervals."),
        figs={3: [("usage_by_season.png", "Share of 3rd- and 4th-and-1 plays that were quarterback sneaks, the Eagles and the rest of the league, by season.")],
              4: [("eagles_vs_league.png", "Sneak conversion rate by season, the Eagles and the rest of the league, with 95% intervals."),
                  ("team_funnel.png", "Every team's sneaks since 2022 against the range a league-average team would land in by chance.")],
              6: [("go_line.png", "The conversion chance needed to go for it on 4th and 1 at each yard line, on study 02's win-probability model and on expected points.")]},
        key=lambda f: [
            ("Converted, same situations: sneak / non-QB run / pass", f"{_pct(f['adjusted']['sneak'][0], 1)} / {_pct(f['adjusted']['run'][0], 1)} / {_pct(f['adjusted']['pass'][0], 1)}"),
            ("Sneak minus non-QB run (95% interval)", f"{100 * f['sneak_minus_run'][0]:+.1f} pts ({100 * f['sneak_minus_run'][1]:+.1f} to {100 * f['sneak_minus_run'][2]:+.1f})"),
            ("Sneak minus non-QB run, 4th down / goal line", f"{100 * f['slices']['4th_down']['sneak_minus_run'][0]:+.1f} / {100 * f['slices']['goal_line']['sneak_minus_run'][0]:+.1f} pts"),
            (f"Eagles' sneaks since {f['push_from']}: converted", f"{f['eagles']['push_era']['phi_conv']} of {f['eagles']['push_era']['phi_n']} ({_pct(f['eagles']['push_era']['phi_rate'], 1)})"),
            ("Eagles minus other teams' sneaks, adjusted (95% interval)", f"{100 * f['eagles']['push_era']['diff_adjusted'][0]:+.1f} pts ({100 * f['eagles']['push_era']['diff_adjusted'][1]:+.1f} to {100 * f['eagles']['push_era']['diff_adjusted'][2]:+.1f}); p = {f['eagles']['push_era']['perm_p']:.2f}"),
            ("Team sneak rate, year-to-year r", f"{f['stability']['yoy_r'][0]:+.2f} ({f['stability']['yoy_r'][1]:+.2f} to {f['stability']['yoy_r'][2]:+.2f})"),
            ("A conversion is worth: 3rd down / 4th down (expected points)", f"{f['swing']['ep_3rd']:.1f} / {f['swing']['ep_4th']:.1f}"),
            ("Sneak edge at the Eagles' volume: wins / points a season", f"{f['value']['league_sneak_vs_run']['wins_per_season']:.2f} / {f['value']['league_sneak_vs_run']['points_per_season']:.0f}"),
            ("4th-and-1 break-even at midfield: win probability / expected points", f"{_pct(f['go_line']['breakeven_wp_at']['50'])} / {_pct(f['go_line']['breakeven_ep_at']['50'])}"),
        ],
        why=[
            "**Head coach and game management:** the fourth-down chart should carry the team's own short-yardage play. With a sneak converting far more often than a handoff on 4th and 1, going is right almost anywhere on expected points; the chart is only as good as the conversion chance it is given.",
            "**Offensive staff and offensive line personnel:** the sneak's edge comes from the play, not from one team, so the question for a staff is whether its quarterback, center and guards can run it often, not whether they can run it better than the Eagles. Interior line mass and the quarterback's comfort under center are what to weigh.",
            "**Pro scouting and advance scouting:** an opponent's sneak rate on 3rd and 1 is a tendency worth a defensive call; its conversion rate on a season of sneaks is mostly noise, so the scouting report should not sell a team's sneak as unstoppable on one year's numbers.",
            "**League and rules:** the play narrowly survived a 2025 vote and drew no 2026 proposal; a club that leans on it should plan for the rule changing, and this page prices what that would cost.",
        ],
        method_eq=[
            r"$\Pr(\text{convert}) = \text{logit}^{-1}(\alpha + \beta_{\text{play type}} + \gamma_{\text{distance}} + \delta_{\text{field position}} + \eta\,\text{4th} + \lambda\,\text{spread} + \tau_{\text{season}})$; adjusted rate for type $k$ = mean over all plays of the prediction with type set to $k$.",
            r"Value per attempt $= \Delta p \times (V_{\text{convert}} - V_{\text{fail}})$, with $V$ in expected points or win probability; per season $=$ value per attempt $\times$ sneaks per game $\times 17$.",
            r"Break-even on 4th down: $p^* = \dfrac{V_{\text{best kick}} - V_{\text{fail}}}{V_{\text{convert}} - V_{\text{fail}}}$; go when $p > p^*$.",
        ],
        validation=lambda f: [
            f"Refit on sneaks and non-QB runs only, the sneak's edge holds in {len(f['robustness'])} versions (main, Eagles left out, {f['push_from']}-{f['current_season']} only, before {f['push_from']} only, strict up-the-middle sneaks, goal line left out, penalty plays left out, regular season only, botched under-center snaps counted as failed sneaks): {min(r['edge'] for r in f['robustness']) * 100:+.1f} to {max(r['edge'] for r in f['robustness']) * 100:+.1f} points, every interval above zero." if all(r['lo'] > 0 for r in f['robustness']) else
            f"Refit on sneaks and non-QB runs only, the sneak's edge in {len(f['robustness'])} versions runs {min(r['edge'] for r in f['robustness']) * 100:+.1f} to {max(r['edge'] for r in f['robustness']) * 100:+.1f} points; {sum(r['lo'] > 0 for r in f['robustness'])} intervals are above zero.",
            f"The Eagles test is run three ways that agree: a game bootstrap of the adjusted gap, a permutation test within season and distance ({f['n_perm']:,} shuffles, p = {f['eagles']['push_era']['perm_p']:.2f}), and a chi-square test of whether any team's sneak rate stands out (p = {f['teams_push_era']['p']:.2f}; {f['teams_push_era']['p_without_phi']:.2f} without the Eagles).",
            f"Stability before value: team sneak rates show no sign of repeating year to year (r = {f['stability']['yoy_r'][0]:+.2f}, 95% interval {f['stability']['yoy_r'][1]:+.2f} to {f['stability']['yoy_r'][2]:+.2f}, intervals resample teams) or between odd and even weeks (r = {f['stability']['split_half_r']:+.2f}), so I price the play, not a team's skill at it.",
            f"The sneak definition is checked against the play text: {f['definition_check']['share_5plus'] * 100:.1f}% of counted sneaks gained 5+ yards, and the sample of counted and excluded plays is in `sneak_definition_sample.csv`.",
            f"The go line is drawn twice, on study 02's win-probability model and on expected points; they disagree in the offense's own half, where the win-probability model values a punt above a sure first down at {f['go_line']['own_half_spots_wp_never_go']} of {f['go_line']['own_half_spots']} spots. I report both and flag the first as a model weakness.",
            "Logic tests on made-up plays (`tests/test_short_yardage.py`) check the sneak definition, the conversion rule, the break-even formula, the permutation test and the standardized rates.",
        ],
        next=["Add participation data (formation and personnel) to tell a push sneak from a plain one and to count plays wiped out by penalties.",
              "Fix the field-position compression in study 02's win-probability model that the own-half go line exposed, then redraw this line.",
              "Price the 2nd-down and 1st-and-goal sneaks the Eagles also run, and the cost of a sneak ban for each team's short-yardage plan."],
        files={"conversion_by_play_type.csv": "Raw conversion by play type and distance with Wilson 95% intervals",
               "robustness_sneak_edge.csv": "The sneak-minus-run edge under each sample and definition, with game-bootstrap intervals",
               "usage_by_season.csv": "Sneak share of 3rd/4th-and-1 plays and sneaks per game, the Eagles and the rest of the league, by season",
               "sneak_conversion_by_season.csv": "Sneak conversion by season, the Eagles and the rest, with 95% intervals",
               "team_sneaks_push_era.csv": "Every team's sneaks since 2022: attempts, conversions, raw and shrunk rates",
               "go_line_4th_and_1.csv": "4th and 1 at every yard line: conversion model, win probability after converting, failing and kicking, and both break-evens",
               "fourth_and_one_calls.csv": "Every real 4th and 1 since 2018 with the bot's break-even and call",
               "ep_first_and_ten.csv": "Expected points of a 1st-and-10 by yard line, used for the expected-points break-even",
               "sneak_definition_sample.csv": "A random sample of plays counted as sneaks and of under-center quarterback runs not counted, with the play text",
               "models.txt": "The conversion logit with errors clustered by game"},
    ),
    "18-separation-cpoe": dict(
        headline=0,
        short="Separation and CPOE",
        tldr=lambda f: [
            f"Each yard of receiver separation at the catch point adds {f['catch_point']['cpoe_per_yard'][0]:.1f} points of CPOE (95% interval {f['catch_point']['cpoe_per_yard'][1]:.1f} to {f['catch_point']['cpoe_per_yard'][2]:.1f}; {f['receiver_games']:,} receiver-games, NFL Next Gen Stats tracking), but across quarterback-seasons his targets' separation explains {100 * f['explain']['r2_sep'][0]:.1f}% of box-score CPOE and nothing out of sample (R² {f['explain']['oos_r2_sep']:+.3f}).",
            f"Separation travels with the receiver: it repeats at r = {f['follow']['receivers']['moved']['r'][0]:.2f} for receivers who change teams ({f['follow']['receivers']['stayed']['r'][0]:.2f} when they stay), while the separation of a quarterback's targets falls to {f['follow']['qbs']['moved']['r'][0]:.2f} when he changes teams ({f['follow']['qbs']['stayed']['r'][0]:.2f} when he stays).",
            f"Box-score (nflfastR) and tracking (NGS) CPOE agree at r = {f['two_cpoe']['r'][0]:.2f}; the part only tracking sees is {100 * f['two_cpoe']['share_gap'][0]:.0f}% of box-score CPOE (95% interval {100 * f['two_cpoe']['share_gap'][1]:.0f}% to {100 * f['two_cpoe']['share_gap'][2]:.0f}%), and tracking CPOE forecasts next season's EPA per dropback no better (out-of-sample R² {f['forecast']['r2']['ngs_cpoe']:.3f} vs {f['forecast']['r2']['cpoe']:.3f}).",
        ],
        question="How much of a quarterback's CPOE is his receivers' separation, and is the tracking version of CPOE the better quarterback number?",
        seasons=lambda f: f"{f['seasons'].split('-')[0]}-{f['current_season']}",
        tags=["Next Gen Stats tracking", "CPOE", "variance decomposition", "year-to-year stability", "out-of-sample test", "player bootstrap", "hypothesis failed"],
        hero=("two_cpoe.png", "Box-score CPOE (nflfastR) against tracking CPOE (Next Gen Stats) for the latest full season's qualified passers."),
        figs={1: [("cpoe_by_separation.png", "Catch rate over nflfastR's expectation by the receiver's average separation at the catch point that game.")],
              4: [("separation_follows.png", "Year-to-year r of separation for receivers and for quarterbacks' targets, split by whether the player changed teams, with 95% intervals.")],
              5: [("which_cpoe.png", "How well each version of CPOE repeats and how well it lines up with next season's EPA per dropback, with 95% intervals.")]},
        key=lambda f: [
            ("CPOE points per yard of separation at the catch point (95% interval)", f"{f['catch_point']['cpoe_per_yard'][0]:.1f} ({f['catch_point']['cpoe_per_yard'][1]:.1f} to {f['catch_point']['cpoe_per_yard'][2]:.1f})"),
            ("Box-score CPOE explained by his targets' separation: in sample / out of sample", f"{100 * f['explain']['r2_sep'][0]:.1f}% / {f['explain']['oos_r2_sep']:+.3f} R²"),
            ("Box-score vs tracking CPOE, r (95% interval)", f"{f['two_cpoe']['r'][0]:.2f} ({f['two_cpoe']['r'][1]:.2f} to {f['two_cpoe']['r'][2]:.2f})"),
            ("Share of box-score CPOE only tracking sees", f"{100 * f['two_cpoe']['share_gap'][0]:.0f}% ({100 * f['two_cpoe']['share_gap'][1]:.0f}% to {100 * f['two_cpoe']['share_gap'][2]:.0f}%)"),
            ("Separation year to year: receivers who moved / quarterbacks who moved", f"{f['follow']['receivers']['moved']['r'][0]:.2f} / {f['follow']['qbs']['moved']['r'][0]:.2f}"),
            ("Year-to-year r: box-score / tracking CPOE", f"{f['repeat']['cpoe']['yoy'][0]:.2f} / {f['repeat']['ngs_cpoe']['yoy'][0]:.2f}"),
            ("Next-season EPA per dropback, out-of-sample R²: box-score / tracking CPOE", f"{f['forecast']['r2']['cpoe']:.3f} / {f['forecast']['r2']['ngs_cpoe']:.3f}"),
            ("Attempts with a measured separation", f"{100 * f['sep_coverage']:.0f}% of {f['attempts']:,}"),
        ],
        why=[
            "**Quarterback evaluation and pro scouting:** box-score CPOE is not badly polluted by open receivers. Separation is the receiver's and barely moves a quarterback's season CPOE, so a club can keep using public CPOE for quarterbacks while reading the tracking version next to it, not instead of it.",
            "**Pro personnel (receivers):** separation at the catch point is one of the steadier receiver traits here, and it holds when a receiver changes teams, so it is a fair input to a receiver evaluation (with the caveat that it is measured when the ball arrives).",
            "**The draft room and free agency for quarterbacks:** a passer whose box-score CPOE sits well above his tracking CPOE was throwing easier balls than the play-by-play shows; that gap repeats, so it is a question for the film, not noise.",
            "**Analytics staff:** the next step is the frame-level version on the club's own tracking feed (or the public Big Data Bowl files), which measures separation on every throw instead of a game average.",
        ],
        method_eq=[
            r"$\text{CPOE}_{\text{box}} = \bar{c} - \bar{p}_{\text{nflfastR}}$, $\text{CPOE}_{\text{tracking}} = \bar{c} - \bar{p}_{\text{NGS}}$, so $\text{CPOE}_{\text{box}} \approx \text{CPOE}_{\text{tracking}} + (\bar{p}_{\text{NGS}} - \bar{p}_{\text{nflfastR}})$.",
            r"Share of $\text{CPOE}_{\text{box}}$ carried by a part $= \operatorname{cov}(\text{CPOE}_{\text{box}}, \text{part}) / \operatorname{var}(\text{CPOE}_{\text{box}})$.",
            r"$R^2_{\text{oos}} = 1 - \sum_{\text{test}} (y - \hat{y}_{\text{train fit}})^2 / \sum_{\text{test}} (y - \bar{y}_{\text{train}})^2$.",
        ],
        validation=lambda f: [
            f"Held out: separation's fit to quarterback CPOE on {f['train']} scores R² {f['explain']['oos_r2_sep']:+.3f} on {int(f['train'].split('-')[1]) + 1}-{f['seasons'].split('-')[1]} (with aggressiveness {f['explain']['oos_r2_sep_aggr']:+.3f}; the tracking gap {f['explain']['oos_r2_gap']:+.3f}).",
            f"Forecast test of next season's EPA per dropback: fit on {f['forecast']['train_pairs']} pairs starting {f['train']}, scored on {f['forecast']['test_pairs']} starting {f['test']}; intervals resample quarterbacks in both sets and refit on every draw ({f['boot']:,} draws).",
            f"Before the 2025 rebuild of the NGS model (2018-2024 only, {f['robust_2018_2024']['n']} quarterback-seasons): box-score vs tracking r = {f['robust_2018_2024']['r']:.2f}, gap share {100 * f['robust_2018_2024']['share_gap']:.0f}%, separation R² {100 * f['robust_2018_2024']['r2_sep']:.1f}%.",
            "Every interval resamples whole players (receivers or quarterbacks), so a player's repeat seasons are not counted as independent.",
            "Logic tests on made-up data (`tests/test_separation_cpoe.py`) check the attempt filter, the separation join, receiver-game CPOE, the weighted slope, the separation bins, the gap, the shares adding to one, the season pairing, and the frame-level nearest-defender, arrival-frame and ball-distance functions in `nflan/tracking.py`.",
        ],
        next=["Frame-level separation on every throw from x-y tracking (the NFL's Big Data Bowl 2026 files: 2023 passing plays with tracking before and after the throw and the ball's landing spot), with `nflan/tracking.py`: separation at the throw and at arrival, then a completion model that knows them, against nflfastR's on the same plays.",
              "Credit separation to the route and the receiver, net of scheme, with receivers who change teams as the test.",
              "Grade the read: separation of the open receivers the quarterback did not throw to, which needs every receiver's x-y at the throw."],
        files={"cpoe_by_separation.csv": "Receiver-game targets, catches, expected catches and CPOE by separation bin",
               "separation_follows.csv": "Year-to-year r of separation for receivers and quarterbacks' targets, movers against stayers, with 95% intervals",
               "qb_board_20XX.csv": "Every qualified passer (one file per season): box-score and tracking CPOE, the gap over the league, his targets' separation over the league and the CPOE it accounts for, coverage, aggressiveness"},
    ),

    "19-play-action-motion": dict(
        headline=0,
        short="Play Action and Motion",
        tldr=lambda f: [
            f"Play action adds {f['play_action']['epa'][0]:+.3f} EPA per dropback (95% interval {f['play_action']['epa'][1]:+.3f} to {f['play_action']['epa'][2]:+.3f}; {f['play_action']['pa']:,} fakes since {f['by_season'][0]['season']}) once the situation, quarterback and defense are held fixed, {100 * f['play_action']['epa'][0] / f['play_action']['raw'][0]:.0f}% of its raw edge; the gain is big plays, with more sacks.",
            f"Motion before or at the snap changes EPA by {f['motion']['pass']['epa'][0]:+.3f} on dropbacks ({f['motion']['pass']['epa'][1]:+.3f} to {f['motion']['pass']['epa'][2]:+.3f}) and {f['motion']['run']['epa'][0]:+.3f} on runs ({f['motion']['run']['epa'][1]:+.3f} to {f['motion']['run']['epa'][2]:+.3f}), even as its use went from {100 * f['by_season'][0]['motion_rate']:.0f}% of plays to {100 * f['by_season'][-1]['motion_rate']:.0f}%.",
            f"How well a team runs changes the value of its fakes by {f['establish_run']['run_epa']['slope'][0]:+.4f} per 0.05 EPA per run ({f['establish_run']['run_epa']['slope'][1]:+.3f} to {f['establish_run']['run_epa']['slope'][2]:+.3f}); 10 more points of use change it by {f['diminishing']['usage']['slope'][0]:+.3f}, with an interval ({f['diminishing']['usage']['slope'][1]:+.3f} to {f['diminishing']['usage']['slope'][2]:+.3f}) too wide to call it flat.",
        ],
        question="Are play action and pre-snap motion worth it with the situation held fixed, do they hold when used more, and does play action need the run?",
        seasons=lambda f: f["seasons"],
        tags=["FTN charting", "EPA", "fixed effects", "clustered errors", "out-of-sample test", "diminishing returns"],
        hero=("edges.png", "What play action and motion add in EPA per play: the raw gap in gray, and the gap with the situation, offense and defense held fixed in colour."),
        figs={4: [("usage.png", "The adjusted play-action edge by how often the team fakes in its other games, and by how many fakes the defense has already seen that day, with 95% intervals.")],
              5: [("run_game.png", "The adjusted play-action edge for teams split into fifths by how well they run, with 95% intervals.")],
              6: [("trend.png", "How often teams used motion and play action each season, and the adjusted edge of each that season, with 95% intervals.")]},
        key=lambda f: [
            ("Play action, EPA per dropback: raw / situation held fixed (95% interval)", f"{f['play_action']['raw'][0]:+.3f} / {f['play_action']['epa'][0]:+.3f} ({f['play_action']['epa'][1]:+.3f} to {f['play_action']['epa'][2]:+.3f})"),
            ("Play action: 20-yard plays / sacks / success, percentage points", f"{f['play_action']['outcomes']['explosive'][0]:+.1f} / {f['play_action']['outcomes']['sack'][0]:+.1f} / {f['play_action']['outcomes']['success'][0]:+.1f}"),
            ("Motion, EPA per play: dropbacks", f"{f['motion']['pass']['epa'][0]:+.3f} ({f['motion']['pass']['epa'][1]:+.3f} to {f['motion']['pass']['epa'][2]:+.3f})"),
            ("Motion, EPA per play: designed runs", f"{f['motion']['run']['epa'][0]:+.3f} ({f['motion']['run']['epa'][1]:+.3f} to {f['motion']['run']['epa'][2]:+.3f})"),
            ("Change in the play-action edge per 10 points of use", f"{f['diminishing']['usage']['slope'][0]:+.3f} ({f['diminishing']['usage']['slope'][1]:+.3f} to {f['diminishing']['usage']['slope'][2]:+.3f})"),
            ("Change in the play-action edge per 0.05 EPA per run", f"{f['establish_run']['run_epa']['slope'][0]:+.3f} ({f['establish_run']['run_epa']['slope'][1]:+.3f} to {f['establish_run']['run_epa']['slope'][2]:+.3f})"),
            (f"Play-action edge fit on {f['held_out']['train']} / on {f['held_out']['test']}", f"{f['held_out']['play_action']['train_edge'][0]:+.3f} / {f['held_out']['play_action']['test_edge'][0]:+.3f}"),
            ("Year to year, r: play-action rate / a team's play-action edge", f"{f['repeat']['rate_yoy'][0]:.2f} / {f['repeat']['edge_yoy'][0]:.2f}"),
        ],
        why=[
            "**Offensive coordinator:** the play fake earns its place, most clearly on first down, and its value does not move with how well the team runs, so a cold run game is no reason to drop it. Price it as a shot call: bigger plays, more sacks.",
            "**Offensive coordinator, on motion:** motion is not worth points by being there. Use it for a reason (to read the coverage, to get a leverage matchup) and do not expect a higher motion rate by itself to lift the offense.",
            "**Self-scout and quality control:** a team's gain per fake over one season is mostly noise, so grade the calls and the film, not the season split.",
            "**Opponent scouting:** play-action and motion rates do carry over from year to year, so last season's rates are a fair first read on a staff that stayed.",
        ],
        method_eq=[
            r"$\tilde{y}_i = \beta\,\tilde{d}_i + e_i$, where $\tilde{y}$ is EPA and $\tilde{d}$ the play-action (or motion) flag, each with the situation controls and the quarterback-season and defense-season averages removed.",
            r"For use and the run game, $\tilde{y}_i = \beta\,\tilde{d}_i + \gamma\,\widetilde{d_i m_i} + e_i$, where $m$ is the team's number in its other games, and $\gamma$ is how the edge changes with it.",
        ],
        validation=lambda f: [
            f"Held out: the play-action edge is {f['held_out']['play_action']['train_edge'][0]:+.3f} fit on {f['held_out']['train']} and {f['held_out']['play_action']['test_edge'][0]:+.3f} ({f['held_out']['play_action']['test_edge'][1]:+.3f} to {f['held_out']['play_action']['test_edge'][2]:+.3f}) on {f['held_out']['test']}: {'the sign holds, at about ' + format(100 * f['held_out']['play_action']['test_edge'][0] / f['held_out']['play_action']['train_edge'][0], '.0f') + '% of the size' if f['held_out']['play_action']['test_edge'][1] > 0 else 'it does not clear zero on the later seasons'}. Motion on dropbacks is {f['held_out']['motion_pass']['train_edge'][0]:+.3f} and {f['held_out']['motion_pass']['test_edge'][0]:+.3f}.",
            f"As a forecast of one play the earlier edge is no use: it changes the later seasons' squared error by {f['held_out']['play_action']['test_r2_x10000'][0]:+.2f} parts in 10,000 ({f['held_out']['play_action']['test_r2_x10000'][1]:+.2f} to {f['held_out']['play_action']['test_r2_x10000'][2]:+.2f}). The edge is an average over hundreds of calls.",
            "Play-action edge under other choices: " + "; ".join(f"{r['version']} {r['edge'][0]:+.3f} ({r['edge'][1]:+.3f} to {r['edge'][2]:+.3f})" for r in f["robustness"]["play_action"][1:]) + ".",
            "Motion on dropbacks under other choices: " + "; ".join(f"{r['version']} {r['edge'][0]:+.3f} ({r['edge'][1]:+.3f} to {r['edge'][2]:+.3f})" for r in f["robustness"]["motion_pass"][1:]) + ".",
            "Logic tests on made-up plays (`tests/test_play_action_motion.py`) check the sample rules, the personnel groups, the other-games averages and the in-game counts, and that the model recovers an edge and a diminishing return I built in while the raw gap does not.",
        ],
        next=["Motion at the snap, split from shifts, once a public source separates them (or from the club's tracking feed).",
              "The look at the snap: box count, safeties and coverage from participation data, to see how much of the remaining edge is the call and how much is the defense the coordinator saw.",
              "What the fake does to the next runs, and the sack cost by protection and time to throw."],
        files={"team_seasons.csv": "One row per team-season: dropbacks, play-action rate, play-action edge with its standard error and its odd-week and even-week values, motion rate, EPA per play, per dropback and per run",
               "robustness.csv": "The play-action and motion edges under every alternative sample or control, with 95% intervals and plays"},
    ),

    "20-coaching-changes": dict(
        headline=0,
        short="Coaching Changes",
        tldr=lambda f: [
            f"Teams that changed head coaches gained {f['raw_change_year1']['w17'][0]:.1f} wins the next season, but teams with the same record that kept theirs gained about as much: the new coach's share is {_ci(f['effect']['w17']['1'])} wins per 17 games ({f['changes_scored']} changes, {f['first_hire']}-{f['last_full']}).",
            f"Years 2 and 3 are no clearer, {_ci(f['effect']['w17']['2'])} and {_ci(f['effect']['w17']['3'])} wins, and {'neither experience nor side of the ball separates the hires' if all(v[1] <= 0 <= v[2] for v in list(f['split_gaps'].values())[:2]) else 'the kind of hire matters'}.",
            f"Clubs weigh a win of luck {100 * f['firings']['luck_over_points'][0]:.0f}% as heavily as an earned win when they fire a coach, and {f['firings']['unlucky']} of {f['firings']['n']} firings followed a record two or more wins worse than the scoring.",
        ],
        question="Does a new head coach make a team better, or was it due to bounce back anyway, and do clubs fire coaches for bad luck?",
        seasons=lambda f: f"{f['first_hire']}-{f['last_hire']}",
        tags=["matched controls", "regression to the mean", "franchise bootstrap", "out-of-sample test", "Pythagorean wins"],
        hero=("bounce.png", "Wins per 17 games for teams that changed coaches and for teams with the same record and margin that did not, from two seasons before the hire to three after."),
        figs={3: [("splits.png", "Wins per 17 games against matched teams that kept their coach: all changes in years 1 to 3, then year 1 by kind of hire, with 95% intervals.")],
              5: [("firings.png", "Every team-season by the wins its scoring earned and the wins it had. Orange teams fired their coach; the labelled ones are the unluckiest.")]},
        tables=lambda f: {7: [f"**The {f['current_season']} class through Week {f['through_week']}.** Wins per 17 games; expected comes from last year's record, margin and EPA.", class_table(f)]},
        key=lambda f: [
            ("Wins gained in year 1, raw", _ci(f["raw_change_year1"]["w17"])),
            ("Wins against matched teams: year 1 / year 2 / year 3", " / ".join(f"{f['effect']['w17'][k][0]:+.2f}" for k in "123")),
            ("Year 1, 95% interval: wins / points a game / net EPA per play", f"{_span(f['effect']['w17']['1'])} / {_span(f['effect']['pd']['1'])} / {_span(f['effect']['epa']['1'], 3)}"),
            ("First-time minus second-chance coach, wins in year 1", _ci(list(f["split_gaps"].values())[0])),
            ("Offensive minus defensive background, wins in year 1", _ci(list(f["split_gaps"].values())[1])),
            ("Chance of a firing per earned win / per win of luck, points", f"{100 * f['firings']['per_points_win'][0]:+.1f} / {100 * f['firings']['per_luck_win'][0]:+.1f}"),
            ("Hires who open a second / third season", f"{100 * f['still_there']['2']['share']:.0f}% / {100 * f['still_there']['3']['share']:.0f}%"),
        ],
        why=[
            "**Ownership:** budget for the bounce before crediting anyone with it. A bad team's next season is usually better under the old coach too, so the case for a change has to rest on something the record does not show.",
            "**General manager:** before a firing, put the point margin and EPA next to the record. A record two wins under the scoring is the kind that comes back by itself.",
            "**Search committee:** nothing here supports a rule about first-time or second-chance coaches, or about offense or defense. Judge the candidate, not the category.",
            "**Pro scouting and schedule planning:** do not mark an opponent up for its new coach. Forecast it from last year's margin and its quarterback.",
        ],
        method_eq=[
            r"$\hat{\tau}_k = \frac{1}{N}\sum_i \Big[ r_{i,t+k} - \frac{1}{|J_i|}\sum_{j \in J_i} r_{j,t+k} \Big]$, where $J_i$ holds the team-seasons that kept their coach within the record and margin windows of change $i$, and $r$ is the result $k$ years on, net of a line in the base year's wins, margin and EPA fit on teams that kept their coach.",
            r"$P(\text{fired}) = a + b\,W^{\text{earned}} + c\,(W - W^{\text{earned}})$, with $W^{\text{earned}}$ the Pythagorean wins; $c/b$ is the weight on luck.",
        ],
        validation=lambda f: [
            f"Held out: knowing that a team changed coaches does not help forecast it. Fit on hires {f['held_out']['train']} and scored on {f['held_out']['test']} ({f['held_out']['w17']['test_rows']} team-seasons), the error is {f['held_out']['w17']['rmse_with']:.2f} wins with the change and {f['held_out']['w17']['rmse_without']:.2f} without it (squared error {f['held_out']['w17']['mse_change'][0]:+.3f}, 95% interval {_span(f['held_out']['w17']['mse_change'], 3)}).",
            "Year-1 wins under other choices: " + "; ".join(f"{r['version']} {_ci(r['effect'])}" for r in f["robustness"][1:]) + ".",
            f"Balance: inside the windows, teams that changed coaches were {abs(f['balance']['w17'][0]):.1f} wins and {abs(f['balance']['pd'][0]):.1f} points a game worse than their matches before the line adjustment, which removes it. One season earlier they were {f['before']['pd'][0]:+.1f} points a game apart ({_span(f['before']['pd'])}), so the version with that season held fixed is the one to check the headline against.",
            f"Least squares on all {f['changes_scored'] + f['kept_scored']} team-seasons gives {_ci(f['regression']['w17']['1'])}, {_ci(f['regression']['w17']['2'])} and {_ci(f['regression']['w17']['3'])} wins for years 1 to 3.",
            "The opening-day coaches in the schedule file give 10 changes each in 2006, 2022 and 2026, which matches ESPN's count of those cycles (read 2027-01-01).",
            "Logic tests on a made-up league (`tests/test_coaching_changes.py`) check that the method finds no effect when teams only bounce back, recovers one I built in, and reads interims, relocations and resignations correctly.",
        ],
        next=["The 2027 openings, each read against this page as the clubs announce them.",
              "Coordinators: play-caller changes are more frequent than head-coaching changes and leave the roster in place.",
              "General managers: split the changes where the front office turned over too."],
        files={"hires.csv": "Every change: old and new coach, how the old one left, experience, background, quarterback change, the base year, the three seasons after and the gap to matched teams",
               "teams_20XX.csv": "Every team this season: record, wins earned on points, luck, margin, EPA and how often a record like it has led to a firing",
               "robustness.csv": "The year-1 effect under every alternative match, sample or model, with 95% intervals"},
    ),
}
