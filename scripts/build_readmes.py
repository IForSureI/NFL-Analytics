"""Write every report README and the top-level README from the saved findings.

Narrative text lives here; every number comes from reports/<slug>/findings.json, so a refresh
(scripts/update.py) rewrites the numbers without anyone retyping them.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports"
YT = "https://www.youtube.com/watch?v="


def F(slug):
    return json.loads((R / slug / "findings.json").read_text())


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def _above(f):
    a = f["rtp_above_league"]; c = f["rtp_above_league_after_correction"]
    n = f["rtp_qbs"]; ch = f["rtp_expected_above_by_chance"]
    if not a:
        return "Nobody sits clearly above the league rate (95% interval)."
    names = " and ".join(a) if len(a) <= 2 else ", ".join(a[:-1]) + " and " + a[-1]
    after = ("None of them stays above it once the test is corrected for checking " + str(n) + " quarterbacks at once."
             if not c else f"After correcting for checking {n} quarterbacks at once, {' and '.join(c)} still {'does' if len(c) == 1 else 'do'}.")
    return (f"{names} {'has' if len(a) == 1 else 'have'} a 95% interval above the league rate. With {n} quarterbacks, about {ch:g} would by chance alone. {after}")


def flag_audit():
    f = F("01-flag-audit")
    era = {k.strip("()").replace("'", "").replace(" ", ""): v for k, v in f["home_edge_by_era"].items()}
    eras = sorted({k.split(",")[0] for k in era})
    old, new = eras[0], eras[-1]
    sk = f["objective_road_skew_top"]
    top = f["rtp_top"]
    mah = f.get("rtp_mahomes", [None, None, None])
    crew = f["crew_spread_latest"]
    return f"""# 01 Flag Audit: do NFL flags really even out?

**Inspired by:** Michael MacKelvie, [We looked at 92,255 flags - NFL refs are biased]({YT}LH3Ck59I8V0).
**Data:** nflverse play-by-play and officials, {f['seasons']} ({f['games']:,} games, {f['flags']:,} accepted flags). Declined and offsetting flags removed.
**Code:** [`projects/flag_audit.py`](../../projects/flag_audit.py)

## What I found
1. **The road team's extra judgment-call flags have shrunk since 2023, and the data cannot yet say they are gone.** In {old}, road teams drew {era[old + ',subjective']:.2f} more subjective flags per game than home teams (holding, pass interference, roughing). Since 2023 the gap is {round(era[new + ',subjective'], 2) + 0:.2f}. Per 100 snaps that is {ci(f['road_subj_per_100_snaps_ci|' + old], 2)} before and {ci(f['road_subj_per_100_snaps_ci|' + new], 2)} since. The drop is {ci(f['road_subj_drop_per_100_snaps_ci'], 2)}. Two cautions. I picked 2023 after looking at the chart, and it gives the biggest drop of the {len(f['drop_by_break_year'])} break years I could have picked. And in close game states only (score within {f['close_score_points']}), the drop is {ci(f['road_subj_drop_per_100_close_snaps_ci'], 2)}, which {'excludes' if f['road_subj_drop_per_100_close_snaps_ci'][1] > 0 else 'includes'} zero.
2. **The road gap that is clearly still there is in rule-book flags.** Road teams still take about {era[new + ',objective']:.2f} extra rule-book flags a game. Neutral zone infractions go against the road defense {pct(sk.get('Neutral Zone Infraction', 0))} of the time, and delay of game against the road offense {pct(sk.get('Delay of Game', 0))}. False starts, the flag fans blame on crowd noise, split almost evenly ({pct(f['false_start_road_share'], 1)} on the road team). Crowd noise is one reading of the first two. This data cannot test it.
3. **Referee crews have a real, modest style.** A crew's flags per game this season predicts next season at r = {f['crew_yoy_r']:.2f} (95% interval {f['crew_yoy_r_ci'][0]:.2f} to {f['crew_yoy_r_ci'][1]:.2f}, {f['crew_pairs']} back-to-back crew seasons, crews resampled). In {f['crew_latest_season']}, {crew[1]}'s crew averaged {crew[0]:.1f} flags a game and {crew[3]}'s averaged {crew[2]:.1f}.
4. **A team's flag luck does not carry over.** Within a season, a team's net subjective flags (drawn minus committed) in odd weeks predicts even weeks at only r = {f['split_r_net']:.2f}. Committing flags is a bit more stable (r = {f['split_r_committed']:.2f}) than drawing them (r = {f['split_r_drawn']:.2f}): discipline is partly real, getting calls is mostly not.
5. **Mahomes is not the roughing-flag king.** Among {mah[2]} QBs with 1,500+ dropbacks since 2018, he ranks #{mah[1]} (by shrunk rate) at {mah[0]:.2f} roughing flags per 100 dropbacks, about the league rate of {f['rtp_league_per100']:.2f}. The top of the list is {top[0][0]} ({top[0][3]:.2f} raw), {top[1][0]} ({top[1][3]:.2f}) and {top[2][0]} ({top[2][3]:.2f}). {_above(f)}
6. **Big calls are real but random.** {f['big_calls']:,} accepted flags ({f['big_calls_reg']:,} in the regular season) moved win probability by 10+ points, about {f['big_calls_per_full_season_reg']:.0f} per full regular season. Pass interference leads. A team's net big calls this year predicts next year at r = {f['big_call_net_yoy_r']:.2f}: no team is owed them.

![Home edge](home_edge.png)
![Crew stability](crew_stability.png)
![Roughing](qb_roughing.png)

## Method
- **Objective vs subjective:** objective flags are facts at the snap (alignment, motion, clock); subjective flags need a judgment about contact or intent. The lists are in [`nflan/penalties.py`](../../nflan/penalties.py).
- **Crews:** the referee's name stands for the crew (officials table, position = Referee). Regular-season crews with 10+ games.
- **Per play and close games:** road minus home subjective flags per 100 scrimmage snaps, for all snaps and for snaps with the score within {f['close_score_points']}. 95% intervals resample games 2,000 times.
- **Split-half reliability:** for each team-season, the odd-week mean vs the even-week mean.
- **Roughing:** flags drawn per dropback, with Wilson 95% intervals and empirical-Bayes shrinkage so small samples are not ranked on noise.

## Limits
- Play-by-play has no tracking data, so this cannot judge whether a single flag was correct.
- The 2023 break was chosen from the chart, not set in advance. Four seasons after it, one of them partial, is a short record.
- {f['rtp_qbs']} quarterbacks are tested against the league roughing rate at once, so about {f['rtp_expected_above_by_chance']:g} would sit above it by chance alone.
- "Big call" uses nflfastR's WPA, which measures the flag plus the play it wiped out.

## Files
`home_edge_by_season.csv`, `home_edge_by_era.csv`, `objective_road_skew_by_type.csv`, `crew_flags_per_game.csv`, `qb_roughing_drawn.csv`, `big_calls_team_season.csv`, `findings.json`
"""


def _wp_vs_nflfastr(f):
    d = f["brier_ours"] - f["brier_nflfastR_vegas_wp"]
    if abs(d) < 0.0002:
        return "level with"
    return f"{abs(d):.4f} {'behind' if d > 0 else 'ahead of'}"


def _card_verdict(f):
    r = f["scorecard_split_half_r"]
    if r >= 0.5:
        return "That is stable enough to rank teams."
    if r >= 0.25:
        return "That is some signal and a lot of noise, so read the card as a description of the season, not a ranking of coaches."
    return "That is mostly noise, so the card describes what happened and does not rank coaches."


def _beats(diff):
    """A paired score difference [point, low, high], lower is better: better, worse, or a tie when the interval spans zero."""
    return "better" if diff[2] < 0 else "worse" if diff[1] > 0 else "tie"


def _holdout_lead(h):
    """The heading for the held-out component test, written from the intervals, whichever way they fall."""
    comps = [("fourth-down conversion", h["convert_4th"]["brier"], "distance_table"), ("field-goal", h["fg"]["brier"], "distance_table"),
             ("punt", h["punt"]["rmse"], "avg_net")]
    avg = [n for n, sc, _ in comps if _beats(sc["model_minus_league_avg"]) == "better"]
    tab = [n for n, sc, b in comps if _beats(sc[f"model_minus_{b}"]) == "better"]
    tie = [n for n, sc, b in comps if _beats(sc[f"model_minus_{b}"]) == "tie"]
    worse = [n for n, sc, b in comps if _beats(sc[f"model_minus_{b}"]) == "worse"]
    a = "All three component models beat the league average" if len(avg) == 3 else f"{len(avg)} of 3 component models beat the league average"
    b = f"{len(tab)} of 3 also beat a simple table"
    if tie:
        b += f" (the {' and '.join(tie)} model{'s' if len(tie) > 1 else ''} only tie{'' if len(tie) > 1 else 's'} it)"
    if worse:
        b += f" (the {' and '.join(worse)} model{'s' if len(worse) > 1 else ''} lose{'' if len(worse) > 1 else 's'} to it)"
    return f"{a} on seasons they never saw; {b}."


def _holdout_test_label(h):
    return f"{h['test']} ({h['test'][-4:]} through Week {h['test_last_week']})"


def _flip_lead(h, top_now):
    fl = h["flips"]; hl = h["headline"]
    verdict = "the headline numbers move" if hl["moves"] else "the headline numbers hold"
    if not hl["moves"] and set(hl["card_top3_held_out"]) != set(top_now):
        verdict += ", though the top of the team card reorders"
    return f"Fit on the training seasons only, the bot changes {pct(fl['components'][0], 1)} of its recommendations, and {verdict}."


def fourth():
    f = F("02-fourth-down-bot")
    h = f["holdout"]; fl = h["flips"]; hl = h["headline"]; pf = f["punt_fix"]
    c4 = h["convert_4th"]; kf = h["fg"]; pu = h["punt"]
    iv = lambda v, k=3: f"{v[0]:.{k}f} ({v[1]:.{k}f} to {v[2]:.{k}f})"
    hs = sorted(hl["go_rate"])
    go_moves = "; ".join(f"{y}: {pct(hl['go_rate'][y][0])} with the production bot, {pct(hl['go_rate'][y][1])} held out" for y in hs)
    lost = "; ".join(f"{y}: {v[0]:.2f} and {v[1]:.2f}" for y, v in sorted(hl["wp_lost_per_team_game"].items()))
    moved = (f"By the rule I set before running it, the headline numbers move: {', '.join(hl['reasons'])}." if hl["moves"] else
             "By the rule I set before running it (a go rate outside its 95% interval, a team outside its 90% interval, or the two team cards correlating below 0.90), the headline numbers do not move.")
    togo = {"(0, 1]": "1 yard", "(1, 2]": "2 yards", "(2, 4]": "3-4 yards", "(4, 7]": "5-7 yards", "(7, 10]": "8-10 yards", "(10, 99]": "11+ yards"}
    ex = "; ".join(f"{togo.get(b, b)} to go: {a:.0f} in training, {t:.0f} in the test seasons" for b, a, t, n in h["extra_yards"] if a != t)
    kr = h["fg_in_range"]["brier"]["model_minus_distance_table"]
    fg_in = {"tie": f" Inside the {h['fg_max_dist_train']}-yard range the bot offers, the field-goal model only ties the distance table.",
             "worse": f" Inside the {h['fg_max_dist_train']}-yard range the bot offers, the field-goal model loses to the distance table.",
             "better": f" Inside the {h['fg_max_dist_train']}-yard range the bot offers, the field-goal model still beats the distance table."}[_beats(kr)]
    title_tail = " The answer shifts when the bot is fit only on earlier seasons." if hl["moves"] else ""
    g = f["go_rate_clear_spots"]; ys = sorted(g)
    last_full = ys[-2]; cur = ys[-1]
    gb = pf["go_rate_before"]
    top_now = [x[0] for x in f["most_costly"]]
    top_same = ("the same three teams lose the most" if set(hl["card_top3_held_out"]) == set(top_now) else
                f"the three teams that lose the most change from {', '.join(top_now)} to {', '.join(hl['card_top3_held_out'])}")
    wp_note = ("So the recommendations depend more on which seasons train the win-probability model than on which seasons train the three components. I have not rebuilt the go rate or the team card with every model held out."
               if fl["components_and_wp"][1] > fl["components"][2] else "I have not rebuilt the go rate or the team card with every model held out.")
    still = ("The go rate still rises and the team card is still mostly noise; the levels are what changed."
             if g[last_full] > g[ys[0]] and gb[last_full][0] > gb[ys[0]][0] and f["scorecard_split_half_r"] < 0.25 and pf["split_half_r_before"] < 0.25
             else "The correction changes more than the levels, so read findings 2 and 7 as new results.")
    gc = f["go_rate_ci"]; gn = f["go_rate_spots"]
    mc = f["most_costly"]; lc = f["least_costly"]
    th = f["go_rate_first_vs_last_full_by_threshold"]
    row = lambda x: f"{x[0]} ({x[1]:.1f}, 90% interval {x[2]:.1f} to {x[3]:.1f})"
    return f"""# 02 Fourth-Down Bot: how often do coaches go when the math says go?{title_tail}

**Inspired by:** Brett Kollmann, [Are analytics ruining football?]({YT}FOnQFk5qy-4) (judge the decision apart from the play), and Michael MacKelvie, [Passing is better...so, why run?]({YT}pPXZlK9puqw) (coaches lag the math). Method follows the public idea of Ben Baldwin's [nfl4th](https://github.com/nflverse/nfl4th), rebuilt from scratch in Python.
**Data:** nflverse play-by-play 2006-{cur}.
**Code:** [`nflan/wp.py`](../../nflan/wp.py), [`nflan/fourth.py`](../../nflan/fourth.py), [`projects/fourth_down_bot.py`](../../projects/fourth_down_bot.py)

## What I found
1. **The win-probability model comes close to nflfastR out of sample.** Trained on 2006-2023 and tested on {f['wp_test_plays']:,} plays from 2024-25: Brier score {f['brier_ours']:.4f}, against {f['brier_nflfastR_vegas_wp']:.4f} for nflfastR's spread-adjusted model on the same plays (lower is better). Mine is {_wp_vs_nflfastr(f)} theirs. The two agree at r = {f['corr_with_nflfastR']:.3f}. Calibration sits close to the 45-degree line.
2. **Coaches go for it far more than they used to.** In clear go spots (going adds 2+ win-probability points and still adds some when the models are refit, score within 16, outside the last 5 minutes), teams went {pct(g[ys[0]])} of the time in {ys[0]} (95% interval {pct(gc[ys[0]][0])} to {pct(gc[ys[0]][1])}, {gn[ys[0]]} spots) and {pct(g[last_full])} in {last_full} ({pct(gc[last_full][0])} to {pct(gc[last_full][1])}, {gn[last_full]} spots). {cur} so far: {pct(g[cur])} on {gn[cur]} spots ({pct(gc[cur][0])} to {pct(gc[cur][1])}), which {'overlaps' if gc[cur][0] <= gc[last_full][1] and gc[last_full][0] <= gc[cur][1] else 'does not overlap'} the {last_full} interval. The rise does not depend on the 2-point line: at a 1-point line the rate went from {pct(th['1'][0])} to {pct(th['1'][1])}, at 5 points from {pct(th['5'][0])} to {pct(th['5'][1])}.
3. **How sure is the bot?** I refit the win-probability, conversion, field-goal and punt models on {f['n_boot']} resamples of games. The typical fourth down's go-versus-kick margin moves by {f['median_go_boost_se']:.2f} win-probability points (median standard error). {pct(f['share_1pt_gaps_that_hold_up'])} of calls that miss the best option by 1+ point still miss it in 95% of refits, and {pct(f['share_2pt_go_spots_that_hold_up'])} of 2+ point go spots stay go spots. Only those are charged or counted.
4. **{_holdout_lead(h)}** I fit the conversion, field-goal and punt models on {h['train']} and scored them on {_holdout_test_label(h)}, seasons the fit never saw. Intervals are 95%, from resampling whole games, and the model and its baselines are scored on the same resampled games. On {c4['n']:,} fourth-down tries the conversion model predicted {pct(c4['predicted'], 1)} and {pct(c4['actual'], 1)} converted; its Brier score is {iv(c4['brier']['model'], 4)}, against {c4['brier']['league_avg'][0]:.4f} for the league-average rate and {c4['brier']['distance_table'][0]:.4f} for a distance-only table. On {kf['n']:,} field goals it predicted {pct(kf['predicted'], 1)} made and {pct(kf['actual'], 1)} were; Brier {iv(kf['brier']['model'], 4)}, against {kf['brier']['league_avg'][0]:.4f} and {kf['brier']['distance_table'][0]:.4f}. On {pu['n']:,} punts the opponent's start is off by {iv(pu['rmse']['model'], 1)} yards (RMSE), against {pu['rmse']['league_avg'][0]:.1f} for one league-average start and {pu['rmse']['avg_net'][0]:.1f} for the average net punt from the spot; the model's average miss is {pu['bias'][0]:+.1f} yards ({pu['bias'][1]:+.1f} to {pu['bias'][2]:+.1f}).{fg_in} The table has every difference with its interval, and `holdout_calibration.csv` has predicted against actual by bin with counts.
5. **{_flip_lead(h, top_now)}** I rebuilt the bot with the three component models and the field-goal range fit on {h['train']} only, and rescored all {fl['n']:,} fourth downs of {h['test']} ({fl['games']} games). The recommendation changed on {fl['n_flips']:,} of them, {pct(fl['components'][0], 1)} (95% interval {pct(fl['components'][1], 1)} to {pct(fl['components'][2], 1)}); {fl['flips_go_vs_kick']:,} are go against kick and {fl['flips_fg_vs_punt']:,} are field goal against punt. They are the close calls: the median go-versus-kick margin on a flipped call is {fl['median_margin_flipped']:.2f} win-probability points, against {fl['median_margin_all']:.2f} for all fourth downs, and {fl['flips_margin_2plus']} of the {fl['calls_margin_2plus']:,} calls with a margin of 2+ points flipped. Of the {fl['counted_calls']:,} calls the headline numbers are built from (clear go spots and charged misses), {fl['counted_calls_flipped']} flipped. Go rate in clear go spots, {go_moves}. Win probability lost per team-game on charged calls, production and held out, {lost}. The {hl['card_season']} team card correlates r = {hl['card_r']:.3f} between the two versions; the average team moves {hl['card_mean_abs_change']:.2f} points per game and the largest move is {hl['card_biggest_change'][0]} ({hl['card_biggest_change'][1]:.2f} to {hl['card_biggest_change'][2]:.2f}); {top_same}. {moved} With the win-probability model also held to 2006-2023, {pct(fl['components_and_wp'][0], 1)} of recommendations change ({pct(fl['components_and_wp'][1], 1)} to {pct(fl['components_and_wp'][2], 1)}). {wp_note}
6. **The held-out test caught a punt model that was one number; fixing it moved the published numbers.** Until Nov. 15, 2026 a sign error in a monotone constraint made the punt model return the same opponent start, its own {100 - pf['flat_start']:.0f}-yard line, from every punt spot. That is the league-average row in the table above: {pu['rmse']['league_avg'][0]:.1f} yards of error against {pu['rmse']['model'][0]:.1f} for the corrected model. The correction changed the recommendation on {pct(pf['share_recs_changed'], 1)} of the {pf['n']:,} fourth downs since 2018 ({pf['punt_to_go']:,} from punt to go, {pf['go_to_punt']:,} from go to punt, {pf['other']:,} other). Graded the old way, with one league-average start for every punt, the go rate in clear go spots was {pct(gb[ys[0]][0])} in {ys[0]} and {pct(gb[last_full][0])} in {last_full} ({gb[ys[0]][1]} and {gb[last_full][1]} spots); corrected it is {pct(g[ys[0]])} and {pct(g[last_full])}. The team card's odd-against-even r went from {pf['split_half_r_before']:.2f} to {f['scorecard_split_half_r']:.2f} and its year-to-year r from {pf['yoy_r_before']:.2f} to {f['scorecard_yoy_r']:.2f}; the three most costly {f['scorecard_season']} teams were {', '.join(pf['most_costly_before'])} and are now {', '.join(top_now)}. {still} Every other number on this page is from the corrected model.
7. **{f['scorecard_season']} team card (regular season): a description, not a ranking.** Most win probability lost per game on charged calls: {row(mc[0])}, {row(mc[1])}, {row(mc[2])}. Least: {row(lc[-1])}, {row(lc[-2])}, {row(lc[-3])}. Does it repeat? Odd weeks against even weeks of the same season, r = {f['scorecard_split_half_r']:.2f} ({f['scorecard_team_seasons']} team-seasons, 2018-{last_full}); one season to the next, r = {f['scorecard_yoy_r']:.2f}. {_card_verdict(f)} This season {f['scorecard_teams_clear_of_median']} of 32 teams have an interval that clears the league median.
8. **Sanity checks.** 4th-and-1 at midfield, tied, early, even teams: going adds {f['sanity_4th1_midfield_go_boost']:.1f} WP points. 4th-and-10 at your own 20: going costs {abs(f['sanity_4th10_own20_go_boost']):.1f}.

![Go rate](go_rate_trend.png)
![Scorecard](team_scorecard.png)
![Calibration](wp_calibration.png)
![Held-out components](holdout_components.png)

## How the bot works
- **Win probability:** gradient-boosted trees on score, clock, field position, down and distance, timeouts, the second-half kickoff and the point spread. Like nflfastR, the spread fades as the game goes on and a lead counts more late. Monotone constraints keep it football-logical (more points ahead never lowers WP).
- **Go:** P(convert) from every 3rd and 4th down since 2016, by distance, field position and the offense's pregame spread (a better offense converts more), x WP after a first down (median extra yards by distance), plus (1 - P) x WP with the opponent taking over at the spot.
- **Field goal:** make probability by distance, dome and season, then WP after +3 and a kickoff (season-average drive start) or after a miss (opponent at the spot of the kick or the 20). No kick longer than {f['fg_max_dist']:.0f} yards is offered. That is the longest distance at which coaches still kick on at least a quarter of fourth downs; {f['fg_attempts_beyond_range']} of {f['fg_attempts_total']:,} attempts since 2016 were longer, and their make rate reflects strong legs and good conditions, not an average kicker.
- **Punt:** opponent's expected next start from the punt spot (never deeper for a punt from farther back), then WP.
- **Held-out test:** each component is fit on {h['train']} and scored on {h['test']}. Conversion and field goals are scored by Brier score and log loss against the training seasons' league-average rate and a distance-only table of training rates; punts by root mean squared error against the training average start and the training average net punt ({pu['avg_net_train']:.1f} yards, touchback at the 20). The held-out bot uses those fits, the field-goal range from the training seasons ({h['fg_max_dist_train']} yards) and the same win-probability model, and is graded by the same refit rule.
- **Grading:** a call is charged only when it misses the best option by 1+ WP point and the miss survives the refits (finding 3).

## Limits
- One average team: it knows the pregame spread, not a team's QB, kicker or short-yardage offense.
- The bot that grades 2018-{cur} uses conversion, field-goal and punt models fit on all of 2016-{cur}, so it has seen the plays it grades. Findings 4 and 5 test the same models on seasons they had not seen; the published numbers still come from the all-seasons fit.
- The held-out test has three seasons, one of them partial ({fl['by_season'][cur][1]:,} fourth downs in {cur}). Fourth-down tries and field-goal attempts are the ones coaches chose, so the test covers the spots coaches try from, not every spot the bot scores.
- In the held-out bot the drive start after a kickoff is still each test season's own average, and the win-probability model is the production one (trained through {int(cur) - 1}); the last line of finding 5 holds the win-probability model out too.
- The before-the-fix numbers in finding 6 are a regrade in the same run, with one league-average start for every punt in the bot and in each refit. They are not read from the earlier page.
- The extra yards gained on a conversion are a training-season median by distance, and the test seasons differ a little ({ex if ex else 'no bucket differs'}).
- The refits vary the win-probability, conversion, field-goal and punt models. The field-goal range and the kickoff start are held fixed, so the true uncertainty is larger than finding 3 shows.
- Third downs feed the conversion model. Defenses play fourth down differently, which a 4th-down flag only partly covers.
- The production win-probability model is trained through {int(cur) - 1}, so seasons through {int(cur) - 1} are scored in sample and only {cur} is out of sample. The 2024-25 test in finding 1 uses a separate model trained through 2023.
- No clock management beyond fixed play lengths, and fake punts count as "go".

## Files
`fourth_downs_scored.parquet` (every 4th down with WP by option and the refit standard errors), `holdout_scores.csv`, `holdout_calibration.csv`, `holdout_fourth_downs.parquet`, `holdout_team_card.csv`, `team_scorecard.csv`, `go_rate_when_math_says_go.csv`, `costliest_calls_current_season.csv`, `wp_calibration_2024_2025.csv`, `kickoff_start_by_season.csv`, `model_summary.txt`, `findings.json`
"""


def _sack_trait(f):
    return ("EPA per sack repeats a little for a rusher." if f["epa_per_sack_repeats"]
            else "EPA per sack is not a repeatable trait of the rusher.")


def sacks():
    f = F("03-sack-leverage")
    c = f["third_down_conversion_by_distance"]; e = f["epa_lost_per_sack"]; b = f["board_top5"]; r = f["board_biggest_risers"]; d = f["third_minus_second_same_distance"]
    return f"""# 03 Sack Leverage: not all sacks are created equal

**Inspired by:** Brett Kollmann, [Not all sacks are created equal.]({YT}o6q1dd0mI8Q). He used PFF data; this rebuilds his table with public play-by-play, tests his second-down point at matched distances, and checks whether a rusher's value per sack repeats.
**Data:** nflverse play-by-play, regular seasons 2016 to now.
**Code:** [`projects/sack_leverage.py`](../../projects/sack_leverage.py)

## What I found
1. **His 3rd-down table roughly replicates.** 3rd-down conversion (first down or touchdown), {f['third_down_window']}: 1-2 yards {c['1-2']}%, 3-6 {c['3-6']}%, 7-10 {c['7-10']}%, 11+ {c['11+']}% (Kollmann, from PFF: 62.8, 46.8, 34.4, 16.3). The closest bucket is within a point; 7-10 yards is about two points lower here.
2. **Distance decides a sack's worth, and at the same distance third down usually costs more.** Expected points taken per sack ({f['sacks_in_table']:,} sacks): 3rd-and-1-2 {e['3&1-2']}, 3rd-and-3-6 {e['3&3-6']}, 3rd-and-7-10 {e['3&7-10']}, 3rd-and-11+ {e['3&11+']}; 2nd-and-1-2 {e['2&1-2']}, 2nd-and-3-6 {e['2&3-6']}, 2nd-and-7-10 {e['2&7-10']}, 2nd-and-11+ {e['2&11+']}. Third down minus second down at the same distance: {d['1-2'][0]:+.2f} at 1-2 yards (95% interval {d['1-2'][1]:+.2f} to {d['1-2'][2]:+.2f}), {d['3-6'][0]:+.2f} at 3-6 ({d['3-6'][1]:+.2f} to {d['3-6'][2]:+.2f}), {d['7-10'][0]:+.2f} at 7-10 ({d['7-10'][1]:+.2f} to {d['7-10'][2]:+.2f}), {d['11+'][0]:+.2f} at 11+ ({d['11+'][1]:+.2f} to {d['11+'][2]:+.2f}). The average third-down sack takes {f['epa_lost_3rd_down_sack_avg']:.2f} points and the average second-down sack {f['epa_lost_2nd_down_sack_avg']:.2f}. The one place a second-down sack matches a third-down sack is third-and-long, where the offense was unlikely to convert anyway.
3. **Why a 2nd-down sack still hurts: it usually ends the series.** {pct(f['share_2nd_down_sacks_to_3rd_and_11plus'])} of 2nd-down sacks leave 3rd-and-11 or longer. The offense extends the series {pct(f['series_success_after_2nd_down_sack'])} of the time after a 2nd-down sack, vs {pct(f['series_success_after_other_2nd_down_dropbacks_no_conversion'])} after other 2nd-down dropbacks that also failed to convert.
4. **{_sack_trait(f)}** For rushers with {f['min_sacks']}+ sacks in back-to-back seasons ({f['epa_per_sack_yoy_pairs']} pairs), EPA per sack repeats at r = {f['epa_per_sack_yoy_r']:.2f} (95% interval {f['epa_per_sack_yoy_ci'][0]:.2f} to {f['epa_per_sack_yoy_ci'][1]:.2f}); odd weeks against even weeks inside a season, r = {f['epa_per_sack_split_half_r']:.2f}. Sack counts repeat at r = {f['sack_count_yoy_r']:.2f} for the same players. So the board below records what happened in {f['board_season']}; it does not rate a rusher's skill at picking his spots, and it should not move a contract number.
5. **{f['board_season']} sacks by value (descriptive).** Top five by expected points taken: {', '.join(f'{x[0]} ({x[2]:g} sacks, {x[3]:.1f} EPA)' for x in b)}. Largest gaps between sack rank and value rank: {', '.join(f'{x[0]} (#{x[2]} in sacks, #{x[3]} in value)' for x in r)}.

![EPA per sack](epa_per_sack.png)
![Board](pass_rusher_board.png)

## Method
- Sacks are dropbacks with `sack == 1`; value is the negative of nflfastR EPA on the play.
- Half sacks get half credit. Boards: 6+ sacks for a full season, 3+ for the season in progress.
- Intervals on the down-and-distance table resample games 1,000 times. Stability intervals resample rushers 2,000 times.
- Series success is nflfastR's `series_success` (the series earned a first down or scored a touchdown; field goals count as failures).

## Limits
- Sacks only. Pressures and hurries need charting (`was_pressure` exists from 2023 in nflverse participation data); that is the next version.
- EPA blames or credits the whole defense, not just the rusher who finished the play.
- No garbage-time filter: sacks in decided games count the same as sacks in close ones.

## Files
`third_down_by_distance.csv`, `epa_lost_per_sack.csv`, `pass_rusher_board_<season>.csv`, `findings.json`
"""


def ci(v, d=2, flip=False):
    """[point, low, high] as 'x (95% interval a to b)'. flip swaps the bounds after a sign change."""
    p, lo, hi = v
    if flip:
        lo, hi = hi, lo
    return f"{p:.{d}f} (95% interval {lo:.{d}f} to {hi:.{d}f})"


def _luck_matched(f):
    a, b = f["lucky_minus_matched_wins"], f["unlucky_minus_matched_wins"]
    clear = [a[2] < 0, b[1] > 0]
    return "exclude zero" if all(clear) else ("include zero" if not any(clear) else "are borderline: one includes zero")


def luck():
    f = F("04-luck-index")
    lk = f["current_luckiest"]; ul = f["current_unluckiest"]
    ys = sorted(int(p.stem.split("_")[1]) for p in (R / "04-luck-index").glob("luck_20*.png"))[-1]
    return f"""# 04 Luck Index: how many wins does chance hand out?

**Inspired by:** Michael MacKelvie, [We Measured "Luck" in the NFL. It's a BIG deal.]({YT}Zfin10hS0YM), which builds on the NFL's own luck work (Tom Bliss).
**Data:** nflverse play-by-play, regular seasons 2006 to now.
**Code:** [`projects/luck_index.py`](../../projects/luck_index.py)

## What I found
1. **Luck does not repeat.** Year-to-year correlation: fumble-recovery luck r = {f['yoy_r_fumble_luck']:.2f}, opponent field-goal luck r = {f['yoy_r_fg_luck']:.2f}, one-score-game record r = {f['yoy_r_one_score_luck']:.2f}, wins above Pythagorean r = {f['yoy_r_wins_over_pythag']:.2f}.
2. **Points predict next year a little better than wins do.** Next season's win % correlates r = {f['r_next_winpct_from_pythag']:.2f} with this season's Pythagorean win % and r = {f['r_next_winpct_from_winpct']:.2f} with actual win %. The gap is {ci(f['r_pythag_minus_r_wins'], 2)}, small but above zero ({f['team_season_pairs']} team-season pairs, teams resampled {f['boot_n']:,} times).
3. **Wins that points do not explain do not carry over.** In a regression of next year's wins on this year's Pythagorean wins and the wins above them, a Pythagorean win is worth {ci(f['next_wins_per_pythag_win'], 2)} wins next year. A win above Pythagorean is worth {ci(f['next_wins_per_luck_win'], 2)}, which is no different from zero.
4. **The lucky fall back, mostly because every good record does.** Teams that won {f['lucky_cutoff_wins']:g}+ games more than their points said ({f['lucky_teams_n']} of them) changed by {f['lucky_change_wins_per17']:+.1f} wins the next year (per 17 games); teams that far below ({f['unlucky_teams_n']}) changed by {f['unlucky_change_wins_per17']:+.1f}. Against teams with the same record (within {f['match_window_wins']:g} win) whose record matched their points, the lucky fell {ci([-x for x in f['lucky_minus_matched_wins']][::1], 1, flip=True)} wins further and the unlucky rose {ci(f['unlucky_minus_matched_wins'], 1)} more. Both intervals {_luck_matched(f)}.
5. **Which luck matters.** With Pythagorean wins held fixed, next year's wins move by {ci(f['next_wins_per_fumble_recovery_over_exp'], 2)} per extra fumble recovery, {ci(f['next_wins_per_fg_point_of_luck'], 2)} per point of opponent field-goal luck, and {ci(f['next_wins_per_one_score_win_over_half'], 2)} per one-score win above half. None is clearly different from zero, so none of them is a skill to pay for.
6. **This season so far.** Above their points: {', '.join(f'{t} ({w:g} win{"" if w == 1 else "s"}, {p:.1f} expected)' for t, w, p in reversed(lk))}. Below: {', '.join(f'{t} ({w:g} win{"" if w == 1 else "s"}, {p:.1f} expected)' for t, w, p in ul)}.

![Regression](luck_regression.png)
![This season](luck_{ys}.png)

## Method
- **Pythagorean wins:** points for and against with exponent 2.37 (the usual NFL value).
- **Fumble luck:** fumbles recovered by the team in its games minus half of all fumbles in its games (a loose ball is close to a coin flip).
- **Field-goal luck:** points the opponent's kicker left short of a logistic make-probability model (distance, dome, season); positive = the opponent missed more than expected.
- **One-score luck:** wins in games decided by 8 or fewer minus half of those games.
- **Matched comparison:** each lucky team is compared with the teams within {f['match_window_wins']:g} win of its record (per 17 games) that finished within 1 win of their Pythagorean record.
- **Intervals:** 95%, from resampling the 32 teams with all their seasons {f['boot_n']:,} times.

## Limits
- No dropped passes or dropped interceptions: public charting of drops starts in 2022 (FTN), so the 20-year version leaves them out.
- The raw fall-back in finding 4 mixes luck with ordinary regression to the mean. The matched comparison separates them, and with {f['lucky_teams_n']} lucky and {f['unlucky_teams_n']} unlucky teams its intervals are wide.
- Fumble luck treats every loose ball as a coin flip. Recovery odds differ by fumble type, which this version ignores.
- Intervals resample teams, not seasons, so a league-wide shock in one year is not covered.

## Files
`team_season_luck.csv`, `luck_<season>.csv`, `findings.json`
"""


def kickoff():
    f = F("05-kickoff-value")
    s = f["by_season"]; ys = sorted(s)
    a, b2, c = s["2023"], s["2024"], s["2025"]
    bk = f["best_kickers"]; br = f["best_returners"]; ls = f["return_epa_by_landing_spot"]; MINR = 20
    return f"""# 05 Kickoff Value: the new kickoff, kickers and returners

**Inspired by:** Brett Kollmann, [Kick Returners are in Absolute Hell.]({YT}ELjLAp4eyic) and [Kickers are taking over the NFL.]({YT}UufAB2UcVMw).
**Data:** nflverse play-by-play, regular seasons 2016-{ys[-1]}. The NFL adopted the dynamic kickoff in 2024 (touchback to the 30) and moved the touchback to the 35 in 2025.
**Code:** [`projects/kickoff_value.py`](../../projects/kickoff_value.py)

## What I found
1. **Returns came back.** Return rate: {pct(a['return_rate'])} in 2023, {pct(b2['return_rate'])} in 2024, {pct(c['return_rate'])} in 2025, {pct(s[ys[-1]]['return_rate'])} in {ys[-1]} so far.
2. **Drives start about five yards further up.** Average start: own {a['avg_start_own']:.1f} in 2023, {b2['avg_start_own']:.1f} in 2024, {c['avg_start_own']:.1f} in 2025. Expected points at the first snap rose from {a['ep_first_snap']:.2f} to {c['ep_first_snap']:.2f}.
3. **Returns start behind the touchback, but that is the rule, not the returner.** Since 2025 the average return starts {abs(f['returned_vs_tb_league']):.1f} yards behind the touchback spot. A ball that lands in the landing zone has to be returned, so the returner cannot choose the 35. The fair baseline is a typical return from where the ball came down: worth {ls['end zone']:+.2f} expected points from the end zone, {ls['1-5']:+.2f} from the 1-5, {ls['6-10']:+.2f} from the 6-10, {ls['11-15']:+.2f} from the 11-15 and {ls['16-20']:+.2f} from the 16-20 (touchback: {f['touchback_epa']:+.2f}).
4. **Against that baseline the data cannot yet tell returners apart.** {f['returns']:,} returns in {f['era']}, with the {f['return_tds_kept']} return touchdowns and {f['return_fumbles_lost_kept']} lost fumbles included. For returners with {MINR}+ returns ({f['returners_rated']}), value per return over expected has a split-half r of {f['returner_split_half_r']:.2f}, and the estimated true spread between returners is {f['returner_signal_sd']:.2f} points per return. {f['returners_clear']} of {f['returners_rated']} have a 90% interval that excludes zero; about {f['returners_clear_expected_by_chance']:.0f} would by chance. The top of the raw list ({', '.join(f'{n} ({t}, {y:+.2f} ± {h:.2f} on {int(k)} returns)' for n, t, k, y, h in br)}) is a list of results, not of proven skill.
5. **Kickers show a small, real spread, and no one is clear of average yet.** Expected points allowed per kickoff, all outcomes, onside kicks and squibs removed ({f['onside_squib_dropped']} dropped): split-half r = {f['kicker_split_half_r']:.2f} across {f['kicker_split_half_n']} kickers, and the estimated true spread is {f['kicker_signal_sd']:.3f} points per kick, about {17 * 5 * f['kicker_signal_sd']:.1f} points over an 85-kick season for a kicker one standard deviation better. After shrinking toward average, the best estimates are {', '.join(f'{n} ({y:+.3f} ± {h:.3f}, {int(k)} kicks)' for n, k, y, h in bk)}; {f['kickers_clear']} of {f['kickers_rated']} intervals exclude zero.

![Era](kickoff_era.png)
![Returners](returners.png)

## Method
- **Season trends:** the receiving team's first snap after each kickoff (merge on game and play order). Touchback spot by rule year: own 25 through 2023, 30 in 2024, 35 from 2025; the code raises an error for a season with no rule entered.
- **Player value:** nflfastR EPA on the kickoff play from the receiving team's side, on kickoffs from the 35. Return touchdowns and lost fumbles stay in. Onside kicks, squibs and kicks recovered by the kicking team are removed.
- **Expected return value:** a gradient-boosted fit of EPA on the yard line where the ball came down (65 minus kick distance), minimum 150 returns per leaf.
- **Estimates:** empirical Bayes (normal-normal): each player's mean is shrunk by signal variance / (signal variance + play variance / n). When the estimated signal variance is zero, every player's estimate is the league average, which is the returner result here.
- **Split-half:** each player's odd-numbered plays against his even-numbered plays, in game order.

## Limits
- Kicker value mixes the kick, the coverage unit and the opponent's return team; play-by-play cannot split them.
- Two seasons of the current rule (one partial) is a small sample: a returner has 20 to 60 returns, and one touchdown moves his average a lot.
- The expected-value fit and the players it grades use the same returns.
- Landing spot is taken from the kick distance in the play-by-play, not from tracking data.

## Files
`kickoffs_by_season.csv`, `return_value_by_landing_spot.csv`, `kickers_2025_on.csv`, `returners_2025_on.csv`, `findings.json`
"""


def passrun():
    f = F("06-pass-run")
    g = f["epa_gap_by_season"]; ys = sorted(g)
    return f"""# 06 Pass vs Run: passing is better, so why run?

**Inspired by:** Michael MacKelvie, [Passing is better...so, why run?]({YT}pPXZlK9puqw) and Brett Kollmann, [Does "establishing the run" even work?]({YT}-W6orkJ_-Qg).
**Data:** nflverse play-by-play, regular seasons {ys[0]}-{ys[-1]}.
**Code:** [`projects/pass_run.py`](../../projects/pass_run.py)

## What I found
1. **Passing beat running on neutral early downs in {f['seasons_pass_better']} of {f['seasons_total']} seasons.** The gap's 95% interval sits above zero in {f['seasons_gap_interval_above_zero']} of them. The gap in expected points per play ranged from {min(g.values()):.2f} to {max(g.values()):.2f}; {ys[-2]} was {g[ys[-2]]:.2f}. Success rate favored passing by {100 * f['success_rate_gap_by_season'][ys[-2]]:.1f} points in {ys[-2]}.
2. **Teams barely moved.** Neutral early-down pass rate went from {pct(f['pass_rate_by_season'][ys[0]])} in {ys[0]} to {pct(f['pass_rate_by_season'][ys[-2]])} in {ys[-2]}.
3. **Teams that pass more than expected are a little more efficient.** Across {f['team_seasons_pooled']} team-seasons, pass rate over expected and EPA per play correlate at r = {ci(f['team_corr_pooled'], 2)}. The sign is positive in {f['team_corr_seasons_positive']} of {f['team_corr_seasons']} full seasons, and single seasons run from {f['team_corr_by_season_range'][0]:.2f} to {f['team_corr_by_season_range'][1]:.2f}. One season is too few teams to read: {ys[-2]} alone is r = {f['team_corr_proe_epa_last_full']:.2f} (95% interval {f['team_corr_last_full_ci'][0]:.2f} to {f['team_corr_last_full_ci'][1]:.2f}).
4. **The same team gets a little better when it passes more.** A team's year-to-year change in pass rate over expected tracks its change in EPA per play at r = {ci(f['within_team_change_corr'], 2)} ({f['within_team_pairs']} back-to-back team seasons). That is about {f['epa_per_play_per_proe_point_within_team']:.3f} EPA per play for each extra point of pass rate. It is still not cause and effect. A team that upgrades at quarterback passes more and scores more for the same reason.

![EPA](epa_pass_vs_run.png)
![PROE](proe_vs_epa.png)

## Method
- Neutral early downs: 1st and 2nd down, win probability 20-80%, more than 2 minutes left in the half; kneels, spikes and two-point tries removed.
- Dropbacks include sacks and scrambles (the true cost of calling a pass).
- Pass rate over expected uses nflfastR's `xpass` model.
- Team-level intervals are 95%, from resampling teams with all their seasons 2,000 times. Season gaps use play-level standard errors, which treat plays as independent.

## Limits
- EPA per play ignores sequencing (does a run set up play action later?). Kollmann's 2nd-down tendency idea is the next test.
- The team-level link is a correlation. Good passing teams choose to pass more, so it does not show that any team would gain by passing more.
- The league gap is an average over plays teams chose. It does not say the next extra pass is worth that much, because defenses adjust.
- The season in progress is left out of the team-level numbers.

## Files
`neutral_early_downs_by_season.csv`, `team_proe_vs_epa.csv`, `findings.json`
"""


def _usd(x):
    return f"-${abs(x):.2f}M" if x < 0 else f"${x:.2f}M"


def _tax_verdict(f):
    """Wording follows the test, so a refresh cannot leave a stale verdict."""
    if f["tax_ratio_ci95"][0] > 1:
        return "sack luck is priced above what it predicts"
    if f["tax_ratio_ci90"][0] > 1:
        return "sack luck looks overpriced, short of the 95% bar"
    return "no clear overpricing of sack luck"


def box_score_tax():
    f = F("07-box-score-tax")
    bl = f["buy_low_last_full"]; sh = f["sell_high_last_full"]; fa = f["fa_buy_targets"]; ca = f["fa_careful"]
    def rusher(x):
        return f"{x[0]} ({x[1]}: {x[2]:g} sacks on {x[3]:g} pressures, {x[4]:.1f} expected)"
    return f"""# 07 The Box-Score Tax: do NFL teams overpay for sacks?

**The question:** where is value hiding that people aren't looking at? My bet: in the gap between what a stat says about the past and what it says about the future. Sacks are the headline pass-rush stat. They are also rare, so they are noisy. Pressures happen two to four times as often. If teams pay for sacks more than sacks predict, a team that shops by pressures buys the same future sacks for less.
**Data:** Pro Football Reference advanced defense ({f['seasons']}), nflverse snap counts, and {f['market_contracts']} veteran edge and interior DL contracts ({f['market_players']} players) from Over The Cap (signed 2019-2026), all via [nflverse](https://github.com/nflverse/nflverse-data). Dollars use the 2026 salary cap (${f['cap_2026_musd']}M).
**Code:** [`projects/box_score_tax.py`](../../projects/box_score_tax.py). Prior work: PFF's Sam Monson made this argument in 2021 with player examples ([link](https://www.pff.com/news/nfl-teams-are-still-paying-for-sacks-in-free-agency-and-the-edge-defender-market-is-suffering-because-of-it)); this study puts a price on it with public data.

## What I found
1. **Pressures repeat; sacks bounce.** For pass rushers with 300+ snaps in back-to-back seasons ({f['rush_pairs']:,} pairs), pressure rate repeats at r = {f['yoy_r_pressure_rate']:.2f}, sack rate at r = {f['yoy_r_sack_rate']:.2f}. This year's pressure rate predicts next year's sack rate (r = {f['r_next_sack_rate_from_pressure_rate']:.2f}) better than this year's sack rate does (r = {f['r_next_sack_rate_from_sack_rate']:.2f}).
2. **Teams pay for sack luck, and it does predict a little.** "Sack luck" means sacks above what a player's pressures predict at his group's rate (edge {f['sacks_per_pressure_by_group']['edge']:.3f}, interior {f['sacks_per_pressure_by_group']['interior']:.3f} sacks per pressure). It barely repeats (r = {f['yoy_r_sack_luck']:.2f} year to year). Holding pressures, snaps, age and the prior season fixed, one lucky sack predicts {f['future_sacks_per_lucky_sack']:.2f} extra sacks next year (95% interval {f['future_sacks_per_lucky_sack_ci'][0]:.2f} to {f['future_sacks_per_lucky_sack_ci'][1]:.2f}), so it is not pure noise. Each one adds about **${f['musd_per_lucky_sack_2026']:.2f}M a year** to a veteran contract (95% interval ${f['musd_per_lucky_sack_ci'][0]:.2f}M to ${f['musd_per_lucky_sack_ci'][1]:.2f}M, 2026 dollars, one deal per player-year, errors clustered by player).
3. **The test: {_tax_verdict(f)}.** Stated before running it: relative to a pressure, is a lucky sack priced above what it predicts? The ratio is {f['tax_ratio']:.2f} (1.00 means fairly priced), with a 90% bootstrap interval of {f['tax_ratio_ci90'][0]:.2f} to {f['tax_ratio_ci90'][1]:.2f} and a 95% interval of {f['tax_ratio_ci95'][0]:.2f} to {f['tax_ratio_ci95'][1]:.2f}; it is above 1 in {100 * f['tax_ratio_share_above_1']:.0f}% of {f['tax_ratio_boot_n']:,} samples that resample players. In dollars, an expected future sack costs about ${f['musd_per_future_sack_via_luck']:.2f}M bought through sack luck (90% interval ${f['musd_per_future_sack_via_luck_ci90'][0]:.2f}M to ${f['musd_per_future_sack_via_luck_ci90'][1]:.2f}M) against ${f['musd_per_future_sack_via_pressure']:.2f}M through pressures (${f['musd_per_future_sack_via_pressure_ci90'][0]:.2f}M to ${f['musd_per_future_sack_via_pressure_ci90'][1]:.2f}M). The wide upper end comes from dividing by a small, noisy number.
4. **It has not clearly faded.** Deals signed {f['recent_deals_label']} ({f['recent_deals_n']} contracts): ${f['recent_deals_price'][0]:.2f}M per lucky sack (95% interval {_usd(f['recent_deals_price'][1])} to {_usd(f['recent_deals_price'][2])}). Deals signed {f['earlier_deals_label']}: ${f['earlier_deals_price'][0]:.2f}M ({_usd(f['earlier_deals_price'][1])} to {_usd(f['earlier_deals_price'][2])}). Across the {f['robust_n']} versions in `robustness_lucky_sack_price.csv` the price runs ${f['robust_min']:.2f}M to ${f['robust_max']:.2f}M, and {f['robust_ci_above_zero']} of {f['robust_n']} intervals exclude zero.
5. **Sacks short of pressures ({f['current_season'] - 1}).** {'; '.join(rusher(x) for x in bl[:4])}.
6. **Sacks ahead of pressures ({f['current_season'] - 1}).** {'; '.join(rusher(x) for x in sh[:3])}. Elite rushers can beat the group rate for years, so this is a list of where the excess sits, not a forecast of decline for any one player.
7. **The {f['fa_class']} free-agent rushers.** Contracts ending after {f['current_season']} (Over The Cap via nflverse), still active in {f['current_season']}, rookie first-rounders with a fifth-year option left out. A flag needs {f['fa_flag_rule']['min_pressures']}+ pressures in {f['current_season'] - 1} and a gap of {f['fa_flag_rule']['luck_cut_sacks']:g}+ sacks between actual and expected. Pressure without the sacks ({f['fa_flag_rule']['buy_n']}): {', '.join(f"{x[0]} ({x[1]}, age {x[6]:g} in {f['current_season'] - 1}, {x[4]:g} pressures, {x[3]:g} sacks)" for x in fa[:5]) or 'none this year'}. Sacks ahead of pressures ({f['fa_flag_rule']['careful_n']}): {', '.join(f"{x[0]} (age {x[5]:g}, {x[3]:g} sacks on {x[4]:g} pressures)" for x in ca[:5]) or 'none'}. Ages and contract status come from the data files and were not news-checked; check both before acting.
8. **Coverage: the same idea failed, and that matters.** I expected interceptions to be the coverage version of sacks. In PFR's charting, interception rate repeats best (r = {f['yoy_r_int_rate']:.2f}), above completion % allowed (r = {f['yoy_r_cmp_pct']:.2f}) and yards per target allowed (r = {f['yoy_r_yds_per_target']:.2f}). The market pays about ${f['musd_per_int_2026']:.2f}M per platform-year interception. Public coverage stats are too noisy to call that a mistake, so I don't.

![Stability](rush_stability.png)
![Tax](sack_tax.png)
![Buy low](buy_low_rushers.png)
![Coverage](coverage_stability.png)

## Method
- **Traded players:** PFR lists a combined row plus one row per team; only the combined row is kept.
- **Pass rushers:** player-seasons with 300+ regular-season defensive snaps, listed DE/DT/DL/NT or with 15+ pressures (catches 3-4 outside linebackers). Edge and interior players get their own sacks-per-pressure rate. PFR pressures = sacks + hurries + knockdowns; "non-sack pressures" removes the sacks so the two are not double counted.
- **Contracts:** veteran deals only (rookie contracts dropped), one deal per player-year (a tag or tender and a long-term deal signed the same year count once: the longer, then richer, deal), at least 0.4% of the cap, matched to the player's season right before signing. Price and prediction models both control for snaps, age, age squared and the season before the platform year (pressures and sacks). Pay is measured as APY as a share of that year's cap, so 2019 and 2026 deals compare fairly. Pay and prediction regressions cluster standard errors by player (many players sign several deals); full output in `models.txt`.
- **The test statistic:** (price per lucky sack / price per pressure) divided by (next-year sacks per lucky sack / next-year sacks per pressure). Both samples are resampled by player 2,000 times. A lucky sack also predicts {f['future_pressures_per_lucky_sack']:.2f} extra pressures next year (95% interval {f['future_pressures_per_lucky_sack_ci'][0]:.2f} to {f['future_pressures_per_lucky_sack_ci'][1]:.2f}), which is not distinguishable from zero.
- **Shrinkage:** a player's own conversion rate carries little signal. The method-of-moments prior is worth about {f['shrink_prior_pressures']:.0f} pressures, so a 40-pressure season moves the estimate of his true rate only slightly; the `sack_luck_shrunk` column shows it.

## Limits
- Pressure charting is PFR's, which differs from PFF and NGS; all charting has judgment in it.
- Contracts reflect more than stats: injuries, scheme fit and run defense. The models hold pressures, snaps, age and the prior season fixed but not those.
- The prediction sample needs 300+ snaps in back-to-back seasons, so players who were hurt or lost their jobs drop out.
- Pay is average per year, not guarantees or cash in the first three years.
- The future outcome is next season's sacks. A team may also be paying for pressure it expects in later years or for run defense.
- Free-agent status comes from Over The Cap via nflverse and can lag a new extension or a retirement. Check a player's status before acting.
- The platform season is the season before signing, which mis-times in-season extensions slightly.
- PFR's current-season file lags the snap counts, so player ratings use full seasons only.

## Files
`rusher_contracts_with_platform.csv`, `rusher_sack_luck_board.csv`, `free_agents_{f['fa_class']}_rushers.csv`, `models.txt`, `findings.json`
"""


def yac_tax():
    f = F("08-yac-tax")
    y = f["yoy_r"]; pr = f["predict_next_yards_per_yard"]; pc = f["predict_ci"]; pay = f["musd_per_100_yards"]; pci = f["musd_per_100_yards_ci"]
    fut = f["musd_per_100_future_yards"]
    def lst(xs):
        return ", ".join(f"{x[0]} ({x[1]}, {x[2]:,.0f} yds, {x[3]:+.0f} YAC over expected)" for x in xs)
    return f"""# 08 The YAC Tax: do teams pay receivers for yards after the catch that won't come back?

**The question:** study 07 tested whether teams pay for sacks beyond what pressures predict. Receivers have the same shape of problem. A receiver's yards split three ways, using NFL Next Gen Stats tracking: air yards on his catches, the yards after the catch a typical receiver would get on those same catches (expected YAC), and **YAC above expected**, where broken tackles, missed angles and luck live. If YAC above expected repeats less than the rest but is paid like the rest, it is a tax.
**Data:** NFL Next Gen Stats receiving ({f['seasons']}, qualified receivers, {f['player_seasons']:,} player-seasons) and {f['market_contracts']} veteran WR/TE contracts from Over The Cap ({f['market_players']} players, signed 2019-2026), via [nflverse](https://github.com/nflverse/nflverse-data). Dollars in 2026 cap terms ($301.2M).
**Code:** [`projects/yac_tax.py`](../../projects/yac_tax.py)

## What I found
1. **Where the catch happens repeats; what happens after is shakier.** Year to year: depth of target r = {y['avg_intended_air_yards']:.2f}, separation r = {y['avg_separation']:.2f}, catch rate r = {y['catch_percentage']:.2f}, YAC per catch r = {y['avg_yac']:.2f}, **YAC above expected per catch r = {y['avg_yac_above_expectation']:.2f}** ({f['pairs']} back-to-back receiver seasons).
2. **A season of YAC above expected is not just luck.** Per catch it is noisy. Over a season each yard of it predicts {pr['yacoe_yds']:.2f} yards the next season (95% interval {pc['yacoe_yds'][0]:.2f}-{pc['yacoe_yds'][1]:.2f}), about the same as an air yard ({pr['air_yds']:.2f}).
3. **No YAC tax detected, and the test could not have seen a moderate one.** Contracts pay ${pay['yacoe_yds']:.2f}M a year per 100 yards of YAC above expected, ${pay['air_yds']:.2f}M per 100 air yards and ${pay['xyac_yds']:.2f}M per 100 expected-YAC yards. Per future yard that is ${fut['yacoe_yds']:.2f}M (YAC above expected, 90% interval ${f['musd_per_100_future_yards_ci90']['yacoe_yds'][0]:.2f}M to ${f['musd_per_100_future_yards_ci90']['yacoe_yds'][1]:.2f}M) against ${fut['air_yds']:.2f}M (air yards, ${f['musd_per_100_future_yards_ci90']['air_yds'][0]:.2f}M to ${f['musd_per_100_future_yards_ci90']['air_yds'][1]:.2f}M) per 100. The test ratio (relative price over relative prediction, 1.00 = fairly priced) is {f['tax_ratio']:.2f}, with a 90% interval of {f['tax_ratio_ci90'][0]:.2f} to {f['tax_ratio_ci90'][1]:.2f} from {f['tax_ratio_boot_n']:,} samples that resample players. That range runs from a discount of about half to a tax of about double, so this is a null result with low power, not proof the market is efficient.
4. **What that means for a front office.** The data gives no reason to discount a receiver's YAC as luck by default. The most stable traits are target depth and separation.
5. **The {f['fa_class']} free-agent receivers.** Contracts ending after {f['current_season']} (Over The Cap, extensions counted), still active: most {f['current_season'] - 1} yards came from {lst(f['fa_top_yards'][:4])}. Leaned most on YAC above expected (100+ yards): {lst(f['fa_leaned'])}. Given finding 2, that is a reason to look closer, not to pass.

![Stability](receiver_stability.png)
![Price vs prediction](yac_tax.png)

## Method
- **Yards split:** air yards on catches = yards - catches x YAC per catch; expected YAC = catches x NGS expected YAC per catch; YAC above expected = catches x NGS YAC above expectation per catch. The three add up to total receiving yards.
- **Prediction:** next season's yards on this season's three parts plus targets; **price:** APY as % of the cap on the platform season's three parts plus targets. Both cluster standard errors by player. Output in `models.txt`.
- **Contracts:** veteran WR/TE deals (rookie deals dropped; one deal per player-year, keeping the longer, then richer, deal when a tag and an extension share a year), at least 0.4% of the cap, platform season = the season before signing.
- **Test:** the same statistic as study 07: (price per YAC-over-expected yard / price per air yard) divided by (next-year yards per YAC-over-expected yard / per air yard), players resampled in both samples.
- **Free agents:** end year from each player's Over The Cap contract history, with extensions added after the deal they extend; first-round rookie deals (fifth-year option) left out; must have played offense this season.

## Limits
- NGS season tables only include qualified receivers, so part-time players and many tight ends are missing.
- Expected YAC is the NFL's model; the split is only as good as it is.
- The prediction sample needs a qualified season in back-to-back years ({f['pairs']} pairs from {f['qualified_seasons']:,} qualified seasons), so receivers who were hurt or lost their role drop out.
- Contract status can lag a new extension. Puka Nacua and George Pickens (franchise tag) were both in the final year of their deals as of this writing; check before acting.

## Files
`receivers_{f['current_season'] - 1}.csv`, `free_agents_{f['fa_class']}_receivers.csv`, `robustness_price_per_100_yards.csv`, `models.txt`, `findings.json`
"""


def _tf_verdict(f):
    """The title follows the tests, so a refresh cannot leave a stale verdict."""
    stick = "takeaways don't repeat like the rest of a defense" if f["yoy_r_diff"]["epa_noto_minus_to_rate"][1] > 0 else "takeaways repeat about like the rest of a defense"
    fool = {"held": "and a takeaway year does fool people about the defense",
            "failed": "but a takeaway year does not fool people about the defense (that half of the hypothesis failed)",
            "inconclusive": "but whether a takeaway year fools people, the data cannot tell"}[f["fooled_verdict"]]
    return f"{stick}, {fool}"


def _ci(v, d=2, pre=""):
    """'x (95% interval lo to hi)', with an extra decimal when a bound rounds to zero."""
    dd = d + 1 if (round(v[1], d) == 0 and v[1] != 0) or (round(v[2], d) == 0 and v[2] != 0) else d
    return f"{pre}{v[0]:.{dd}f} (95% interval {v[1]:.{dd}f} to {v[2]:.{dd}f})"


def _bt_text(bt):
    """The back-test sentence follows the result: a working sell flag gives up more points than its controls, a buy flag fewer."""
    wrong = [k for k, sign in (("sell", 1), ("buy", -1)) if sign * bt[k]["vs_matched"][0] < 0]
    clear = [k for k in bt if not bt[k]["vs_matched"][1] < 0 < bt[k]["vs_matched"][2]]
    w = (" and ".join(wrong) + (" estimate points" if len(wrong) == 1 else " estimates point") + " the wrong way") if wrong else "both estimates point the expected way"
    if not clear:
        return f"Neither interval excludes zero and the {w}, so the flags show where points lean on takeaways and carry no tested forecast edge."
    return f"The {' and '.join(clear)} interval{'s exclude' if len(clear) > 1 else ' excludes'} zero, and the {w}."


def turnovers_forced():
    f = F("11-turnovers-forced")
    y = f["yoy_r"]; yr = f["yoy_r_raw"]; d = f["yoy_r_diff"]; rn = f["r_next_pa"]; o = f["oos"]; sp = f["oos_splits"]; c = f["components_pa_per_sd"]
    pr = f["player_yoy"]; py = f["pfr_yoy"]; bt = f["backtest"]; rob = f["top5_robustness"]; g = f["top5_pa_change_vs_matched"]
    T, E = "takeaways per 100 plays", "EPA allowed, no-takeaway plays"
    def team(x):
        rec = f"{x['def_rec']} of {x['opp_fum_known']} loose balls recovered"
        return (f"**{x['team']}** ({x['games']} games: {x['takeaways']} defensive takeaways, {x['ints']} interceptions, {rec}; takeaway rate #{x['to_rank']}; "
                f"{x['pa_pg']:.1f} points allowed per game, #{x['pa_rank']}; EPA allowed without takeaways #{x['epa_noto_rank']}). "
                f"Takeaways {'took' if x['to_pts'] < 0 else 'cost'} about {abs(x['to_pts']):.1f} points a game {'off' if x['to_pts'] < 0 else 'onto'} the board against a league-average rate; "
                f"history says about {abs(x['to_pts_carry']):.1f} of that carries into weeks {f['through_week'] + 1}+")
    sell = "; ".join(team(x) for x in f["sell"]) or "none this week"
    buy = "; ".join(team(x) for x in f["buy"]) or "none this week"
    leaders = ", ".join(f"{n} ({t}, {k})" for n, t, k in f["current_int_leaders"])
    split_txt = "; ".join(f"{k} {v[T]:.2f} vs {v[E]:.2f}" for k, v in sp.items())
    n_split = len(sp)
    fool_txt = {"held": "The hypothesis held here: takeaway defenses gave back more points than same-points defenses.",
                "failed": "The interval rules out the gap my hypothesis predicts, so that half of the hypothesis failed.",
                "inconclusive": (f"My hypothesis predicts a gap of about {f['top5_gap_predicted_if_fooled']:+.2f} points per game (if takeaway points carried nothing next year and the rest carried like EPA, "
                                 f"the {f['top5_takeaway_points_saved']:.2f} points a game these defenses' takeaways saved would cost them about that much more than their controls). "
                                 f"The main interval holds both that value and zero ({sum(r['pa_change_vs_matched'][1] <= f['top5_gap_predicted_if_fooled'] <= r['pa_change_vs_matched'][2] for r in rob)} of the {len(rob)} versions hold the predicted value): the test cannot tell a takeaway year from any other good year, so I call it inconclusive, not failed.")}[f["fooled_verdict"]]
    return f"""# 11 Turnovers Forced: {_tf_verdict(f)}

**The question:** do defenses that force a lot of turnovers keep doing it, and does a takeaway-heavy year fool people about a defense? This is the defensive version of [study 04](../04-luck-index/) (luck in the win column) and [study 07](../07-box-score-tax/) (headline stats that do not repeat). My bet going in: takeaways are rare, noisy events, so a defense's takeaway rate would repeat less than the rest of its work, and next year's points allowed would follow the defense underneath the takeaways.
**Data:** nflverse play-by-play, regular seasons {f['seasons']} ({f['team_seasons']} team-seasons, {f['pairs']} back-to-back pairs) plus {f['current_season']} through Week {f['through_week']} (pulled {f['pbp_pulled']}, last game {f['current_last_game_date']}); nflverse snap counts {f['player_seasons_range']} for {f['player_seasons']:,} defensive back and linebacker seasons with {f['min_snaps']}+ snaps; Pro Football Reference advanced defense via [nflverse](https://github.com/nflverse/nflverse-data) ({f['pfr_seasons']}) for the comparison with study 07.
**Code:** [`projects/turnovers_forced.py`](../../projects/turnovers_forced.py)

## What I found
1. **Takeaways repeat less than the rest of a defense, and who falls on the ball does not repeat at all.** With each season's league average taken out (league interceptions fell from {f['league_int_rate_first_last'][0]:.2f} to {f['league_int_rate_first_last'][1]:.2f} per 100 dropbacks over these years, a shared trend that would otherwise look like a team trait), takeaways per play repeat year to year at r = {_ci(y['to_rate'])} and interceptions per dropback at r = {y['int_rate'][0]:.2f}. EPA per play allowed on plays without a takeaway repeats at r = {y['epa_noto'][0]:.2f}; the gap is {_ci(d['epa_noto_minus_to_rate'])} against takeaways and {_ci(d['epa_noto_minus_int_rate'])} against interceptions. The share of the offense's loose balls a defense recovers repeats at r = {_ci(y['fum_rec_share'])}, forced fumbles at {y['ff_rate'][0]:.2f}. The pass-rush proxy, a sack or QB hit per dropback, repeats at {y['press_rate'][0]:.2f}, success rate allowed at {y['succ_noto'][0]:.2f} and points allowed at {y['pa_pg'][0]:.2f}. Without taking the league trend out, interceptions look stickier ({yr['int_rate']:.2f}) than they are.
2. **For next year's points, EPA without turnovers beats takeaways, modestly.** This year's EPA allowed without takeaways correlates r = {rn['epa_noto'][0]:.2f} with next year's points allowed per game (both against the league average); takeaways per play, r = {rn['to_rate'][0]:.2f} (negative: more takeaways, fewer points). The gap is {_ci(f['r_next_pa_diff_epa_noto_minus_to_rate'])}. Out of sample, EPA has the lower error in {f['oos_epa_beats_to_in']} of {n_split} splits (points per game, takeaways vs EPA: {split_txt}); in the base split (fit on seasons {f['oos_train']}, scored on {f['oos_test']}, each predicting the next, {f['oos_n'][1]} pairs) the difference is {_ci(f['oos_rmse_to_minus_epa'])}. Adding takeaways to EPA lowers the error in {f['oos_adding_to_helps_in']} of {n_split} splits, so I find no signal in takeaways that EPA misses. The best single predictor is this year's points allowed, and none of them explains more than {100 * max(v['r2'] for v in o.values()):.0f}% of next year's points.
3. **How much of the points takeaways save carries into next year is too imprecise to pin down.** In the same season, a one-standard-deviation higher takeaway rate goes with {abs(f['pa_per_sd_same_year']['to_rate_sd'][0]):.2f} fewer points allowed per game, holding EPA without takeaways fixed; next season, {abs(f['pa_per_sd_next_year']['to_rate_sd'][0]):.2f} fewer, a carry share of {100 * f['carry_share_to_rate'][0]:.0f}% (95% interval {100 * f['carry_share_to_rate'][1]:.0f}% to {100 * f['carry_share_to_rate'][2]:.0f}%). For EPA without takeaways the share is {100 * f['carry_share_epa_noto'][0]:.0f}% ({100 * f['carry_share_epa_noto'][1]:.0f}% to {100 * f['carry_share_epa_noto'][2]:.0f}%). Split into parts, interceptions keep {abs(c['int_rate']['next_year']):.2f} of {abs(c['int_rate']['same_year']):.2f} points per SD (next-year interval {c['int_rate']['next_year_ci'][0]:+.2f} to {c['int_rate']['next_year_ci'][1]:+.2f}); forced fumbles ({c['ff_rate']['next_year']:+.2f}, {c['ff_rate']['next_year_ci'][0]:+.2f} to {c['ff_rate']['next_year_ci'][1]:+.2f}) and recovery share ({c['fum_rec_share']['next_year']:+.2f}, {c['fum_rec_share']['next_year_ci'][0]:+.2f} to {c['fum_rec_share']['next_year_ci'][1]:+.2f}) keep nothing I can detect, and were worth little to begin with ({abs(c['ff_rate']['same_year']):.2f} and {abs(c['fum_rec_share']['same_year']):.2f} points per SD).
4. **Top-5 takeaway defenses lose most of the takeaways; whether their points allowed fall back further than other good defenses', the test cannot tell.** The {f['top5_n']} top-5 takeaway seasons ({f['seasons'].split('-')[0]}-{int(f['seasons'].split('-')[1]) - 1}) averaged {f['top5_takeaways_pg'][0]:.2f} defensive takeaways per game against a league {f['league_takeaways_pg']:.2f}; the next year, {f['top5_takeaways_pg'][1]:.2f}. They kept {100 * f['top5_excess_retained'][0]:.0f}% of their edge (95% interval {100 * f['top5_excess_retained'][1]:.0f}% to {100 * f['top5_excess_retained'][2]:.0f}%); {100 * f['top5_still_top5_next']:.0f}% were top-5 again. Their points allowed rose {f['top5_pa_change'][0]:.2f} per game. Against defenses from the same season that allowed the same points (within {f['match_window_ppg']:g}) without the takeaways ({f['top5_matched_n_used']} of the {f['top5_n']} found such controls), the difference is {g[0]:+.2f} points per game ({g[1]:+.2f} to {g[2]:+.2f}). {fool_txt} Across all {len(rob)} versions in `robustness_top5.csv` the gap runs {min(r['pa_change_vs_matched'][0] for r in rob):+.2f} to {max(r['pa_change_vs_matched'][0] for r in rob):+.2f}, and {sum(r['pa_change_vs_matched'][1] < 0 < r['pa_change_vs_matched'][2] for r in rob)} of the {len(rob)} intervals cross zero.
5. **Players: a defensive back's interceptions per snap barely repeat; his pass breakups do.** For defensive backs with {f['min_snaps']}+ snaps in back-to-back seasons ({pr['DB']['pairs']:,} pairs, {f['player_seasons_range']}, each season's average taken out), interceptions per snap repeat at r = {_ci(pr['DB']['ints100'])}, pass breakups at r = {pr['DB']['pbu100'][0]:.2f}, and this year's breakups say nothing about next year's interceptions (r = {pr['DB']['pbu_predicts_next_int'][0]:.2f}). The {f['db_5plus_int_n']} defensive back seasons with 5+ interceptions averaged {f['db_5plus_int_mean'][0]:.2f}, then {f['db_5plus_int_mean'][1]:.2f} the next year, keeping {100 * f['db_5plus_int_retained'][0]:.0f}% of their per-snap edge over the average ({100 * f['db_5plus_int_retained'][1]:.0f}% to {100 * f['db_5plus_int_retained'][2]:.0f}%).
6. **How that fits study 07.** Study 07 found interception rate repeats best of the public coverage stats in PFR's charting, and it still does here: per target (40+ targets, {f['pfr_pairs']} pairs, {f['pfr_seasons']}) r = {py['int_rate'][0]:.2f}, above completion % allowed ({py['cmp_pct'][0]:.2f}) and yards per target ({py['ypt'][0]:.2f}). Both findings hold. Per target is the friendlier denominator: the same players' interceptions per snap repeat at r = {py['int_per_snap'][0]:.2f}, and all defensive backs with {f['min_snaps']}+ snaps at {pr['DB']['ints100'][0]:.2f}. Being the stickiest of a noisy set is not the same as being sticky: even at r = {py['int_rate'][0]:.2f}, about {100 * (1 - py['int_rate'][0]):.0f}% of a big interception year should be expected to go away.
7. **The {f['current_season']} list, through Week {f['through_week']}: a description, not a forecast.** The rule, set before I ran it: flag a defense when its takeaway rate is worth {f['flag_rule']['to_pts_ppg']:g}+ points per game against a league-average rate (points per takeaway from a weeks 1-{f['split_week']} model on {f['inseason_n']} team-seasons). Sell, points allowed lean on takeaways ({f['flag_rule']['sell_n']}): {sell}. Buy, takeaways have cost points ({f['flag_rule']['buy_n']}): {buy}. The same rule run at Week {f['split_week']} in {f['seasons']} flagged {bt['sell']['n']} sells and {bt['buy']['n']} buys; against same-season defenses that had allowed about the same points, the sells' points allowed moved by {bt['sell']['vs_matched'][0]:+.2f} per game over the rest of the season ({bt['sell']['vs_matched'][1]:+.2f} to {bt['sell']['vs_matched'][2]:+.2f}) and the buys' by {bt['buy']['vs_matched'][0]:+.2f} ({bt['buy']['vs_matched'][1]:+.2f} to {bt['buy']['vs_matched'][2]:+.2f}). {_bt_text(bt)} Individual interception leaders so far (team where the interceptions came): {leaders}. Over full seasons, a defensive back keeps about {100 * f['db_5plus_int_retained'][0]:.0f}% of a big interception year's edge into the next.

![Stability](stability.png)
![Prediction](predict_points.png)
![Top 5](top5_regression.png)
![Fooled test](fooled_test.png)
![Players](player_interceptions.png)
![{f['current_season']}](buy_sell_{f['current_season']}.png)

## Method
- **Plays:** regular-season runs and dropbacks with an EPA value and a down (penalty no-plays, special teams and two-point tries are left out). Teams are tracked as franchises (STL to LA, SD to LAC, OAK to LV), so relocations keep their year-to-year pairs.
- **Takeaways:** defensive takeaways only: an interception (`interception`) or a fumble lost by the offense (`fumble_lost`) on those plays. Muffed punts and kickoff fumbles a team recovers are not counted, so official takeaway totals can run a few higher. A fumble after an interception return belongs to the defense, so it is not counted twice.
- **Forced fumbles and recovery share:** offense fumbles (`fumbled_1_team` = the offense) with `fumble_forced`; recovery share = fumbles the defense recovered (`fumble_recovery_1_team`) over offense fumbles with a recovery team (out-of-bounds fumbles have none and are left out). League share over {f['seasons']}: {f['league_fum_rec_share_pooled']:.3f}.
- **Pass-rush proxy:** dropbacks (`qb_dropback`) with a sack or a QB hit, each dropback counted once (most sacks are also marked as hits). Play-by-play has no full pressure charting before 2023.
- **EPA and success without takeaways:** nflfastR EPA per play and success rate allowed, on plays with no takeaway. Points allowed are final scores, so they include return touchdowns given up by the offense and special teams.
- **League trend out:** for stability, prediction and carry, every team measure is taken relative to that season's league average (player rates relative to their position group's season average). The raw year-to-year values are kept in findings.json (`yoy_r_raw`).
- **Intervals:** 95%, from {1000:,} resamples of franchises (team questions) or players (player questions) with all their seasons. Regressions in `models.txt` cluster errors by franchise.
- **Carry share:** the coefficient on a measure in next year's points-allowed regression divided by its coefficient in this year's, both with EPA without takeaways and takeaway rate together.
- **Top-5 test:** top 5 by takeaways per game each season ({f['seasons'].split('-')[0]}-{int(f['seasons'].split('-')[1]) - 1}, so a next season exists); ties at the cut ({f['top5_seasons_with_tie_at_cut']} seasons) are broken by takeaways per play. Controls are teams from the same season outside the top 10 that allowed within {f['match_window_ppg']:g} point per game of the top-5 team; the gap is the top-5 team's change minus the controls' mean change. The predicted gap is the EPA carry share times the points per game the top-5 teams' takeaways saved against the league (same-year regression).
- **{f['current_season']} list:** takeaway points = (team takeaways per 100 plays minus the league's) times {abs(f['inseason_pa_per_takeaway_per_100']):.2f} points per game, the weeks 1-{f['split_week']} coefficient with EPA without takeaways held fixed. The carry share for the rest of a season is {100 * f['inseason_carry_share_to'][0]:.0f}% ({100 * f['inseason_carry_share_to'][1]:.0f}% to {100 * f['inseason_carry_share_to'][2]:.0f}%). The back-test matches each flagged team with same-season teams within {2 * f['match_window_ppg']:g} points per game.
- **Players:** from `interception_player_id`, `forced_fumble_player_1/2_player_id` and `pass_defense_1/2_player_id` (the interceptor, also credited with the pass defensed, is taken out of breakups), joined to snap counts through the nflverse player table. A leader's current team comes from his latest snap-count row.

## Limits
- No opponent adjustment: a defense that faced interception-prone quarterbacks gets credit for them.
- Points allowed include points the defense did not give up (pick-sixes and return touchdowns), which adds noise to every prediction here.
- The top-5 test has low power: its intervals are about {g[2] - g[1]:.1f} points per game wide, against a predicted effect of {f['top5_gap_predicted_if_fooled']:+.2f}.
- The in-season test splits at Week {f['split_week']}; with a {f['current_games_range'][0]}-{f['current_games_range'][1]} game sample, a team's takeaway rate is about {100 * f['current_reliability_to_rate']:.0f}% signal by the split-half test ({f['split_half']['to_rate']['split_half_r']:.2f} between odd and even weeks over a season).
- Player rates are per snap, not per target or per coverage snap: public data has no coverage assignments. The per-target check covers only {f['pfr_seasons']}.
- Interceptions include tipped balls and quarterback errors the defender did little to cause, and play-by-play cannot tell them apart.

## Files
`team_season_defense.csv`, `top5_takeaway_seasons.csv`, `robustness_top5.csv`, `backtest_week10_flags.csv`, `buy_sell_{f['current_season']}.csv`, `models.txt`, `findings.json`
"""


def _bq_verdict(f):
    """The title follows the result: whether the expected wins a $10M backup saves are worth its extra cost at either price per win."""
    u = f["upgrade"]
    if u["value_musd_league_price"] >= u["cost_gap_musd"]:
        return f"a start costs a tenth of a win, and a ${f['pricey_musd']:.0f}M backup earns its money"
    return f"a start costs a tenth of a win, but a ${f['pricey_musd']:.0f}M backup does not pay for itself"


def backup_qb_value():
    f = F("12-backup-qb-value")
    e = f["effect"]; q = f["quality_model"]; c = f["contract_model"]; u = f["upgrade"]; v = f["upgrade_via_quality"]
    h = f["starts_by_history"]; r = f["rest_of_season"]; lg = f["usd_per_win_league_check"]; rob = f["robustness"]; ur = f["upgrade_robustness"]
    s17 = f["backup_starts_per_17"]; wpp = f["wins_per_point_margin"]
    per_season = s17[0] * f["wins_per_start_via_margin"]
    spot = "; ".join(f"**{x['team']}** ({x['starter']}, backup {x['backup']}: {x['exp_backup_starts_rest']:.1f} expected backup starts x {abs(x['wins_lost_per_start']):.2f} wins = "
                     f"{abs(x['exp_wins_lost_rest']):.2f}, 95% interval {abs(x['exp_wins_lost_rest_hi']):.2f} to {abs(x['exp_wins_lost_rest_lo']):.2f}; {x['news_note']})" for x in f["spotlight"])
    out_now = "; ".join(f"{x['team']} ({x['news_note']})" for x in f["already_on_backup"] if x.get("news_note"))
    n_out = len(f["already_on_backup"])
    sp_v = next((x for x in rob if x["version"].startswith("pregame spread")), None)
    others = [x for x in rob if x is not sp_v]
    ratio = lg["replacement_3_wins"] / f["usd_per_win_qb_market"][0]
    agree = max(f["wins_per_start_via_epa"], f["wins_per_start_via_margin"], f["wins_per_start_direct"]) - min(f["wins_per_start_via_epa"], f["wins_per_start_via_margin"], f["wins_per_start_direct"]) < 0.04
    cb = c["margin_per_pct_cap_boot"]; cr = c["margin_per_pct_cap_with_record"]
    held = u["value_musd_league_price"] < u["cost_gap_musd"]
    top = f["spotlight"][0] if f["spotlight"] else None
    return f"""# 12 The Backup Quarterback: {_bq_verdict(f)}

**The question:** every March a club decides how much to spend on the quarterback who is not supposed to play, and few people put a price on it. How many wins does a team lose when its starter misses a game, how much does the backup's quality change that, and what is a good backup worth in cap dollars? My bet going in: backup starts are common and costly enough that a good backup is underpriced insurance. {"The first half held; the second did not." if held else "Both halves held."}
**Data:** nflverse play-by-play, regular seasons {f['seasons']} ({f['team_games']:,} team-games, {f['team_seasons']} team-seasons) plus {f['current_season']} through Week {f['current_through_week']} (pulled {f['pbp_pulled']}, last game {f['current_last_game']}); Over The Cap contracts via [nflverse](https://github.com/nflverse/nflverse-data) (the deal each backup was playing on, and {f['qb_market_contracts']} veteran quarterback deals for the market price); nflverse injury reports (2009+) and the nflverse depth chart of {f['depth_chart_date']}. Dollars are in 2026 cap terms (${f['cap_2026_musd']}M).
**Code:** [`projects/backup_qb_value.py`](../../projects/backup_qb_value.py). Builds on [study 04](../04-luck-index/) (points to wins).

## What I found
1. **A backup start costs about {abs(e['margin'][0]):.1f} points of margin, or {abs(f['wins_per_start_via_margin']):.2f} wins.** Against the same team's games with its starter in the same season ({f['fe_team_seasons']} team-seasons, {f['fe_backup_games']:,} backup starts), holding opponent and home field fixed, a backup start lowers team EPA per dropback by {abs(e['epa_db'][0]):.3f} (95% interval {abs(e['epa_db'][2]):.3f} to {abs(e['epa_db'][1]):.3f}), points scored by {abs(e['pf'][0]):.1f} ({abs(e['pf'][2]):.1f} to {abs(e['pf'][1]):.1f}) and point margin by {abs(e['margin'][0]):.1f} ({abs(e['margin'][2]):.1f} to {abs(e['margin'][1]):.1f}). {"Three ways to wins agree" if agree else "Three ways to wins give"}: EPA to points ({abs(e['epa_db'][0]):.3f} x {f['dropbacks_per_game_backup']:.0f} dropbacks = {abs(f['epa_points_per_game']):.1f} points) to wins gives {abs(f['wins_per_start_via_epa']):.3f}; margin to wins gives {abs(f['wins_per_start_via_margin']):.3f} (95% interval {abs(f['wins_per_start_via_margin_ci'][1]):.3f} to {abs(f['wins_per_start_via_margin_ci'][0]):.3f}); the win rate itself falls {abs(e['win'][0]):.3f} ({abs(e['win'][2]):.3f} to {abs(e['win'][1]):.3f}). Across the other {len(others)} definitions in `robustness_cost_per_start.csv` (final week dropped, starter came back later, starter listed Out or Doubtful on the injury report, and others) the cost runs {min(abs(x['margin']) for x in others):.1f} to {max(abs(x['margin']) for x in others):.1f} points.{f" With the closing point spread as the opponent control it is {abs(sp_v['margin']):.1f} ({abs(sp_v['margin_hi']):.1f} to {abs(sp_v['margin_lo']):.1f}), {abs(sp_v['wins_per_start']):.3f} wins; that version understates the cost, because the line already prices a backup start announced before kickoff." if sp_v else ""}
2. **Teams average {s17[0]:.1f} backup starts a season, and a starter who missed games the year before misses more.** Over {f['seasons']} a quarterback other than the season starter started {100 * f['backup_share_of_games']:.1f}% of games (benchings included): {s17[0]:.2f} per 17 (95% interval {s17[1]:.2f} to {s17[2]:.2f}); {f['backup_starts_per_17_recent']:.2f} in {f['recent_label']}. {100 * f['share_seasons_with_backup_start']:.0f}% of team-seasons had at least one backup start and {100 * f['share_seasons_4plus']:.0f}% had four or more. A starter who missed no games the year before was followed by {h['missed 0 the year before']['per_17'][0]:.1f} backup starts ({h['missed 0 the year before']['per_17'][1]:.1f} to {h['missed 0 the year before']['per_17'][2]:.1f}; {h['missed 0 the year before']['n']} team-seasons); one who missed 1-3, {h['missed 1-3']['per_17'][0]:.1f}; 4+, {h['missed 4+']['per_17'][0]:.1f} ({h['missed 4+']['per_17'][1]:.1f} to {h['missed 4+']['per_17'][2]:.1f}; only {h['missed 4+']['n']} team-seasons); a new starter, {h['not a season starter the year before']['per_17'][0]:.1f}, which includes benchings. At about {abs(f['wins_per_start_via_margin']):.2f} wins a start, the average team loses about {abs(per_season):.2f} wins a season to backup starts.
3. **A backup with a better record loses less, but backups' records are bunched together.** Each +0.10 of the backup's career EPA per dropback before the season (shrunk toward what backups do when they start, {f['backup_epa_db_when_starting']:+.3f}, with a prior worth {f['shrink_k_dropbacks']:.0f} dropbacks) is worth {f['margin_per_010_backup_prior'][0]:.1f} points of margin a start (95% interval {f['margin_per_010_backup_prior'][1]:.1f} to {f['margin_per_010_backup_prior'][2]:.1f}), or {f['wins_per_start_per_010_backup_prior'][0]:.3f} wins. But the spread of backups' records is narrow (SD {f['backup_prior_sd']:.3f} after shrinkage; {100 * f['backup_prior_n_zero_share']:.0f}% of backup starts went to quarterbacks with no prior dropbacks), so one standard deviation of backup quality is worth about {f['backup_prior_sd'] * f['wins_per_start_per_010_backup_prior'][0] * 10:.3f} wins a start. The starter's own record should matter too (a better starter leaves more to lose), and the estimate points that way, but it is not clear of zero: {q['margin']['sp_c'][0] / 10:+.2f} points a start per +0.10 of the starter's record (95% interval {q['margin']['sp_c'][1] / 10:+.2f} to {q['margin']['sp_c'][2] / 10:+.2f}).
4. **Paying a backup more goes with a smaller drop, but the link is weak: {c['margin_per_pct_cap'][0]:.2f} points a start per 1% of the cap.** For the {100 * f['backup_contracts_found_share']:.0f}% of backup starts where I found the deal the backup was playing on ({c['backup_games']:,} starts, {c['team_seasons']} team-seasons; average {c['mean_apy_pct']:.1f}% of the cap), each extra 1% of the cap in APY goes with {c['margin_per_pct_cap'][0]:.2f} points of margin a start (95% interval {c['margin_per_pct_cap'][1]:.2f} to {c['margin_per_pct_cap'][2]:.2f} with errors clustered by franchise; {cb[0]:.2f} to {cb[1]:.2f} when franchises are resampled{", which crosses zero" if cb[0] < 0 else ""}). With the backup's record in the same model, pay adds {cr[0]:.2f} ({cr[1]:.2f} to {cr[2]:.2f}){": once the record is known, the contract tells me little more" if cr[1] < 0 else ""}. Pay buys a better record, but not much of one: +1% of the cap goes with {f['prior_per_pct_cap'][0]:+.4f} career EPA per dropback (95% interval {f['prior_per_pct_cap'][1]:+.4f} to {f['prior_per_pct_cap'][2]:+.4f}; {f['prior_backups_n']} backup stints).
5. **Dollars per win: ${f['usd_per_win_qb_market'][0]:.1f}M from the quarterback market, ${lg['replacement_3_wins']:.0f}M league-wide.** Veteran quarterback deals ({f['qb_market_contracts']} contracts, {f['qb_market_players']} players, 2011-2026) pay {f['qb_market_pct_per_010'][0]:.1f}% of the cap (95% interval {f['qb_market_pct_per_010'][1]:.1f}% to {f['qb_market_pct_per_010'][2]:.1f}%) per +0.10 platform-season EPA per dropback, ${f['musd_per_010_epa']:.1f}M in 2026 dollars; +0.10 over a season is worth {f['wins_per_010_epa_season']:.2f} wins (0.10 x {f['dropbacks_per_game']:.0f} dropbacks x 17 games x {wpp[0]:.4f} wins per point of margin), so the market pays ${f['usd_per_win_qb_market'][0]:.1f}M a win ({f['usd_per_win_qb_market'][1]:.1f} to {f['usd_per_win_qb_market'][2]:.1f}). The league-wide check, cap spent above a minimum-salary roster over wins above a replacement team, gives ${lg['replacement_2_wins']:.0f}M to ${lg['replacement_4_wins']:.0f}M a win for a replacement team of 2 to 4 wins. The league-wide figure is {ratio:.1f} times the quarterback-market one. One likely reason is that the cap holds the best quarterbacks' pay below their value, so the quarterback market is cheap per win; another is that platform EPA is a noisy measure of what teams pay for. I show both.
6. **A ${f['pricey_musd']:.0f}M backup over a ${f['cheap_musd']:.0f}M one saves about {u['wins_per_season'][0]:.2f} wins a season, worth ${u['value_musd'][0]:.1f}M to ${u['value_musd_league_price']:.1f}M, {"short of" if held else "more than"} the ${u['cost_gap_musd']:.0f}M it costs.** Value = expected backup starts ({s17[0]:.1f}) x the per-start gap ({u['apy_pct_pricey'] - u['apy_pct_cheap']:.2f}% of the cap x {c['margin_per_pct_cap'][0]:.2f} points = {u['margin_per_start_gap'][0]:.2f} points, x {wpp[0]:.4f}) x dollars per win: {u['wins_per_season'][0]:.3f} wins (95% interval {u['wins_per_season'][1]:+.3f} to {u['wins_per_season'][2]:+.3f}; above zero in {100 * u['share_draws_positive']:.0f}% of draws). Through prior efficiency instead (what the extra pay buys in career EPA, times what that is worth) it is {v['wins_per_season'][0]:.3f} ({v['wins_per_season'][1]:.3f} to {v['wins_per_season'][2]:.3f}). At the quarterback-market price that is ${u['value_musd'][0]:.2f}M ({_usd(u['value_musd'][1])} to {_usd(u['value_musd'][2])}) and {"no bootstrap draw" if u['share_draws_value_above_cost'] == 0 else f"{100 * u['share_draws_value_above_cost']:.1f}% of draws"} reach{"es" if u['share_draws_value_above_cost'] == 0 else ""} ${u['cost_gap_musd']:.0f}M; at the league-wide price, ${u['value_musd_league_price']:.2f}M. The upgrade breaks even only for a team expecting {u['breakeven_starts_league_price']:.0f}+ backup starts a season at the league price ({u['breakeven_starts']:.0f}+ at the quarterback-market price). Across the {len(ur)} samples in `robustness_two_vs_ten.csv` the value runs ${min(x['value_musd_league'] for x in ur):.2f}M to ${max(x['value_musd_league'] for x in ur):.2f}M at the league price. The data favors shopping on a backup's record over his price: the record predicts the drop (finding 3), and pay buys little record (finding 4).
7. **No {f['current_season']} team with its starter in place stands to lose more than {f['exposure_max_eligible']:.2f} wins to backup starts the rest of the way.** For each team I take the starter and backup from the depth chart of {f['depth_chart_date']}, expect backup starts at the rate history shows after game {r['cut_game']} for a team's starter so far with or without a record of missed games ({100 * r['history']['rate'][0]:.1f}% of remaining games, 95% interval {100 * r['history']['rate'][1]:.1f}% to {100 * r['history']['rate'][2]:.1f}%, vs {100 * r['no_history']['rate'][0]:.1f}%; {r['seasons']}), and cost each start from both quarterbacks' records. Starters with an injury history (checked against news on {f['news_checked']}), most exposed first: {spot}. Also in the chart: {'; '.join(f"{x['team']} ({x['starter']}, backup {x['backup']}, {abs(x['exp_wins_lost_rest']):.2f}: {x['news_note']})" for x in f['chart_notes_other'])}. Exposure across all teams with their starter in place runs {f['exposure_min_eligible']:.2f} to {f['exposure_max_eligible']:.2f} wins{f", and the top team's interval reaches down to {abs(top['exp_wins_lost_rest_hi']):.2f}, inside the range of the teams below it, so the order is a guide, not a ranking" if top else ""}. {n_out} teams now start a quarterback other than the one who started most of their games (injuries, benchings and releases), among them {out_now}.

![Two vs ten](two_vs_ten.png)
![Cost](cost_per_start.png)
![Starts](backup_starts.png)
![Quality](backup_quality.png)
![Exposure](exposure_{f['current_season']}.png)

## Method
- **Games and quarterbacks:** regular-season games {f['seasons']}. The game's quarterback is the passer with the most dropbacks for his team (`qb_dropback` = 1 with an EPA and a down, credited by `passer_id`, which nflverse fills for scrambles and sacks too). A team's season starter is the quarterback who was the game's quarterback most often (ties: more dropbacks). A backup start is any game the season starter did not quarterback, so benchings count too. Team EPA per dropback uses every dropback with an EPA and a down, including those wiped out by penalties. Two robustness versions move it toward injuries (the starter returned later; the starter was listed Out or Doubtful). Teams are franchises (STL to LA, SD to LAC, OAK to LV).
- **Cost per start:** game-level regressions of team EPA per dropback, points scored, point margin and win (ties = 0.5) on a backup-start indicator with a fixed effect for every team-season, a home indicator and the opponent's quality that season with this game left out (defensive EPA per dropback allowed for EPA; point margin per game for points, margin and wins). Only team-seasons with both kinds of game count. Errors are clustered by franchise; bootstrap intervals resample franchises.
- **Points to wins:** EPA is in points (nflfastR's expected points model), so EPA per dropback x dropbacks per game is points per game. Points to wins: win share on point margin per game across {f['team_seasons']} team-seasons gives {wpp[0]:.4f} wins per point (95% interval {wpp[1]:.4f} to {wpp[2]:.4f}), the slope behind the Pythagorean expectation in [study 04](../04-luck-index/). I did not use study 02's win-probability model: it prices game states, and a whole game's margin already carries what it would add.
- **Backup and starter quality:** career EPA per dropback in seasons before the current one (from 2006), shrunk toward a prior mean with a prior worth k = {f['shrink_k_dropbacks']:.0f} dropbacks (per-dropback noise variance over the variance of true EPA per dropback between quarterbacks, quarterback-seasons with 100+ dropbacks). Backups are shrunk toward what backups do when they start ({f['backup_epa_db_when_starting']:+.3f}), starters toward starters. Both enter as interactions with the backup indicator.
- **Contracts:** the deal in force for the backup that season from his Over The Cap contract history (the latest deal signed on or before the season whose years cover it; an extension covers the years after the deal it extends), APY over the cap in the year signed (the cap read from Over The Cap's own APY and cap-share columns). Rookie and veteran deals are both kept; the veteran-only version is in the robustness file.
- **Dollars per win, quarterback market:** veteran QB deals from 2011 (rookie deals dropped, one deal per player-year, 2%+ of the cap), APY share of the cap on the platform season's EPA per dropback (shrunk toward the league with the same k = {f['shrink_k_dropbacks']:.0f} dropbacks) and dropbacks, platform season = the year before signing, 200+ dropbacks, errors clustered by player. **League-wide check:** {100 * lg['cap_spent_share']:.0f}% of the 2026 cap minus a 53-man roster at the first-year minimum (${lg['roster_min_musd']:.1f}M), over 8.5 minus a replacement team's wins.
- **Value:** expected backup starts per 17 games x wins per start gap x dollars per win. Intervals multiply independent bootstrap draws (franchises resampled for the start rate, the per-start gap and the points-to-wins slope; players for the dollars per win), so they treat those pieces as independent.
- **{f['current_season']} exposure:** the starter and backup are the depth chart's first two quarterbacks. The rest-of-season rate is measured the way it is used: for every team-season {r['seasons']} in which the quarterback who started game {r['cut_game']} was also the team's starter so far ({r['history']['n'] + r['no_history']['n']} team-seasons), the share of the remaining games someone else started. A record of missed games means 4+ games with no dropback, after his first start, as his team's season starter in either of the two seasons before, or a game this season, after his first start, with no dropback (a game he left hurt does not count). Where the news check found that the missed games were a benching (CAR), the lower rate is used. Every team in the chart was checked against news on {f['news_checked']}.

## Limits
- Play-by-play cannot tell an injury from a benching. The injury-report version ({f['injury_report_backup_games']} backup starts with the starter listed Out or Doubtful) gives {abs(next(x['margin'] for x in rob if x['version'].startswith('starter listed'))):.1f} points against {abs(e['margin'][0]):.1f}, but players on injured reserve are not on that report, so it is a narrow sample.
- Games where the starter left hurt after the backup had the most dropbacks count as backup starts; games where he left late count as his. A partial game in either direction blurs the cost a little.
- Backup quality is seen only for backups who played. A team that trusts its backup may also have a starter it is willing to rest, and teams with a bad backup may sign a veteran when the starter goes down.
- Expected value is not the whole case for insurance. A contender's marginal win is worth more than an average one, playoff games are not in this sample, and a club may pay to cut the chance of a lost season, not the average loss.
- The two prices per win differ by {ratio:.1f} times, and both rest on assumptions (the quarterback market's EPA-to-pay slope; a replacement team's wins). {"The conclusion that $" + f"{f['pricey_musd']:.0f}M over $" + f"{f['cheap_musd']:.0f}M does not pay holds at both, but the dollar value does not." if held else "The dollar value depends on which one is right."}
- Careers before 2006 are not in the backup's record, which understates the record of a few veteran backups early in the sample.
- I found the contract in force for {100 * f['backup_contracts_found_share']:.0f}% of backup starts; the rest have no Over The Cap deal covering that season in the nflverse file, so the contract sample may not match the full one.
- The depth chart is nflverse's copy of {f['depth_chart_date']} and can lag a move made since; the team notes are as of {f['news_checked']}.

## Files
`robustness_cost_per_start.csv`, `robustness_two_vs_ten.csv`, `team_seasons.csv`, `rest_of_season_history.csv`, `exposure_{f['current_season']}.csv`, `models.txt`, `findings.json`
"""


def run_game_value():
    f = F("09-run-game-value")
    y = f["yoy_r"]; ci = f["yoy_r_ci"]; po = f["portability"]; pay = f["musd_per_100_yards"]; pci = f["musd_per_100_yards_ci"]
    pr = f["predict_next_yards_per"]; pq = f["predict_next_ypc_per"]; pqc = f["predict_next_ypc_ci"]
    pp = f["musd_per_ypc_part"]; ppc = f["musd_per_ypc_part_ci"]; bs = f["boxscore_model"]; ne = f["r_next_epa"]; nec = f["r_next_epa_ci"]
    fa = f["fa_list"]; last = f["current_season"]; c150 = f["yoy_r_150car"]; cw = f["yoy_r_carry_weighted"]; rp = f["robust_p"]; rr = f["robust_ratio"]
    def yrs(s):
        return s.replace("+", " and ")
    def back(x):
        return f"{x[0]} ({x[1]}, {x[5]:+.2f} on {x[2]:.0f} carries, {yrs(x[9])})"
    pos = [x for x in fa if x[5] > 0]; neg = [x for x in fa if x[5] < 0]
    val = [x for x in fa if str(x[8]).startswith("value")]
    rem = f["fa_removed_after_news_check"]
    other = f["fa_other_100car"]; on = f["fa_other_notes"]
    return f"""# 09 Run Game Value: no mispricing found between the back's part and the blocked part, on a sample too small to rule one out

**The question:** Brett Kollmann's line is that the offensive line sets a back's floor and the back sets his ceiling. NFL Next Gen Stats lets that be measured. It splits every carry into the yards a typical back would gain given his blockers, the defenders, the box count and the space at the handoff (**expected yards**), and the yards he gains over that (**rush yards over expected, RYOE**). If RYOE is the back's part, it should repeat, follow him to a new team, predict next season and be what contracts pay for. My hypothesis going in was that teams pay backs for yards their blocking made as if the back had made them. It failed: contracts pay more for the back's part than for the blocking part, though they pay for both. The back's part also turned out noisier than I expected (most of the spread in yards per carry, but the part that repeats less), and I cannot show the market misprices either part.
**Inspired by:** Brett Kollmann, [The Running Back Problem.]({YT}PLGJLH4xQcA) and [Should Running Backs go in the Top 10?]({YT}8ymN2_OBGuE). Method mirrors studies [07](../07-box-score-tax/) and [08](../08-yac-tax/).
**Data:** NFL Next Gen Stats rushing ({f['seasons']}, qualified rushers only: {f['qualified_seasons']} back-seasons, {f['qualified_players']} backs), nflverse play-by-play {f['seasons'].split('-')[0]}-{last} (through Week {f['through_week']} of {last}), and {f['market_contracts']} veteran RB contracts from Over The Cap ({f['market_players']} backs, signed 2019-2026), all via [nflverse](https://github.com/nflverse/nflverse-data). Dollars in 2026 cap terms (${f['cap_2026_musd']}M).
**Code:** [`projects/run_game_value.py`](../../projects/run_game_value.py)

## What I found
1. **The blocking part of yards per carry repeats more than the back's part.** Year to year ({f['pairs']} back-to-back qualified seasons, {f['pair_players']} backs): expected yards per carry r = {y['xypc']:.2f} (95% interval {ci['xypc'][0]:.2f} to {ci['xypc'][1]:.2f}), raw yards per carry r = {y['ypc']:.2f}, RYOE per carry r = {y['ryoe_pc']:.2f} ({ci['ryoe_pc'][0]:.2f} to {ci['ryoe_pc'][1]:.2f}). The gap is positive in {100 * f['stability_gap_share_positive']:.0f}% of 1,000 bootstrap samples that resample backs, but it narrows for workhorse backs: with 150+ carries in both seasons ({c150['n']} pairs) it is {c150['xypc']:.2f} against {c150['ryoe_pc']:.2f}. RYOE makes up most of the spread in yards per carry ({100 * f['var_share_ypc']['ryoe']:.0f}% of its variance), yet of the yards per carry that carry into next season, {100 * f['share_of_repeatable_ypc_expected']:.0f}% comes through the expected part. Facing more eight-man boxes goes with fewer expected yards (r = {f['r_box8_xypc']:.2f}), and the box share itself repeats (r = {y['box8']:.2f}).
2. **Changing teams: neither part clearly travels better.** For backs who changed teams ({f['changers_n']} pairs), RYOE per carry repeated at r = {po['ryoe_pc']['changers']:.2f} ({po['ryoe_pc']['changers_ci'][0]:.2f} to {po['ryoe_pc']['changers_ci'][1]:.2f}) and expected yards per carry at r = {po['xypc']['changers']:.2f} ({po['xypc']['changers_ci'][0]:.2f} to {po['xypc']['changers_ci'][1]:.2f}); for those who stayed ({f['stayers_n']} pairs), {po['ryoe_pc']['stayers']:.2f} and {po['xypc']['stayers']:.2f}. The changer-minus-stayer differences have 95% intervals of {f['changer_minus_stayer_ci']['ryoe_pc'][0]:.2f} to {f['changer_minus_stayer_ci']['ryoe_pc'][1]:.2f} (RYOE) and {f['changer_minus_stayer_ci']['xypc'][0]:.2f} to {f['changer_minus_stayer_ci']['xypc'][1]:.2f} (expected yards): too few team changes to tell. Expected yards following a back to a new team at all says they are not only the line's; they also carry the back's role and how he is used.
3. **No rushing stat predicts next season's rushing EPA well.** Among {f['predict_epa_n']} qualified back-seasons followed by 100+ carries, expected yards per carry (r = {ne['xypc']:.2f}, {nec['xypc'][0]:.2f} to {nec['xypc'][1]:.2f}) and raw yards per carry (r = {ne['ypc']:.2f}) do best; this season's EPA per carry gives r = {ne['epa']:.2f} and RYOE per carry r = {ne['ryoe_pc']:.2f}. A model with four of them explains {100 * f['epa_model_r2']:.0f}% of next season's EPA per carry.
4. **Contracts pay more per yard for the back's part, not less.** In veteran deals, each 100 platform-year rush yards over expected is paid ${pay['ryoe_yds']:.2f}M a year (95% interval ${pci['ryoe_yds'][0]:.2f}M to ${pci['ryoe_yds'][1]:.2f}M) against ${pay['x_yds']:.2f}M per 100 expected yards (${pci['x_yds'][0]:.2f}M to ${pci['x_yds'][1]:.2f}M), holding rushing touchdowns and receiving yards fixed: {f['price_ratio_ryoe_to_expected_yard']:.2f} times as much (difference p = {f['price_diff_p']:.3f}). Teams pay for the expected part too; its interval excludes zero. The premium is fragile: it stays significant in {f['robust_diff_significant']} of {f['robust_n']} model versions, but falls to {rr['no receiving-yards control']:.2f} times without the receiving control (p = {rp['no receiving-yards control']:.2f}), {rr['plus platform carries']:.2f} times once platform carries are added (p = {rp['plus platform carries']:.2f}) and {rr['multi-year deals']:.2f} times in multi-year deals (p = {rp['multi-year deals']:.2f}). Per carry, +1 yard over expected per carry is paid ${pp['ryoe_pc']:.2f}M a year and +1 expected yard per carry ${pp['xypc']:.2f}M, holding carries, touchdowns and receiving fixed (difference p = {f['price_per_carry_diff_p']:.2f}). Seen through the box score, the market pays for yards per carry, not workload: with yards fixed, 100 more carries lowers pay by {_usd(abs(bs['musd_per_100_carries']))} a year (interval {_usd(abs(bs['carries_ci'][1]))} to {_usd(abs(bs['carries_ci'][0]))}), and RYOE per carry adds nothing measurable once yards and carries are known (R² +{f['r2_gain_from_ryoe']:.3f}). A rushing touchdown adds about ${f['musd_per_td']:.2f}M, and its 95% interval reaches zero (up to ${f['musd_per_td_ci'][1]:.2f}M).
5. **Per carry, both parts carry over about equally, so I can't call the premium a mistake.** Next season's yards per carry (backs with 50+ carries, weighted by carries, {f['predict_ypc_n']} back-seasons) rise {pq['ryoe_pc']:.2f} for each yard over expected per carry ({pqc['ryoe_pc'][0]:.2f} to {pqc['ryoe_pc'][1]:.2f}) and {pq['xypc']:.2f} for each expected yard per carry ({pqc['xypc'][0]:.2f} to {pqc['xypc'][1]:.2f}); the difference is not significant (p = {f['predict_next_ypc_diff_p']:.2f}). In season totals, a yard over expected comes back as {pr['ryoe_yds']:.2f} rushing yards next season and an expected yard as {pr['x_yds']:.2f}, but expected yards are mostly workload (r = {f['r_xyds_with_carries']:.2f} with carries), and a signing team sets the workload itself. Paid somewhat more and predicting slightly more per carry, the back's part looks roughly fairly priced. The evidence does not support a tax in either direction.
6. **The {f['fa_class']} free-agent backs.** Contracts ending after {last} (Over The Cap, extensions counted), active in {last}, first-round option deals left out, each name checked against news on November 12, 2026. {len(fa)} have 100+ carries in NGS season rows for {last - 1} and {last}; ranked by RYOE per carry, above expectation: {'; '.join(back(x) for x in pos)}. Below: {'; '.join(back(x) for x in neg)}. Value flags (RYOE over +0.3 a carry, at or below the list's median pay of ${f['fa_median_apy_musd']:.2f}M): {', '.join(x[0] for x in val)}. Kimani Vidal is a restricted free agent; Zach Charbonnet tore his ACL in the January 2026 playoffs; Brian Robinson Jr. went on injured reserve on November 7. Given finding 1, one or two seasons of RYOE per carry is a weak signal; the CSV also gives each back's RYOE shrunk toward zero, and the news note behind every name. {('Removed after the news check: ' + '; '.join(f'{a} ({b})' for a, b in rem) + '.') if rem else ''} {len(other)} more free-agent backs have 100+ carries in play-by-play but fewer than 100 in NGS season rows, so no RYOE: {'; '.join(f'{x[0]} ({x[1]}, {x[2]} carries: {on.get(x[0], "")})' for x in other)}.

![Stability](stability.png)
![Team changers](team_changers.png)
![Prediction](predict_epa.png)
![Price](rb_price.png)
![Free agents](free_agent_rbs.png)

## Method
- **Yards split:** for each back-season, RYOE = NGS `rush_yards_over_expected`; expected yards = rushing yards minus RYOE, so the two parts add to his rushing yards exactly. Per-carry versions divide both by all carries, so yards per carry = expected yards per carry + RYOE per carry. NGS's own expected-yards column runs about {f['ngs_untracked_yards_mean']:.0f} yards a season below this because a few carries have no tracking; using it instead leaves the price ratio about the same (see `robustness_price_per_100_yards.csv`).
- **Samples:** NGS season rows (week 0, regular season) list qualified rushers only; RYOE starts in 2018. EPA, success rate and touchdowns come from nflverse play-by-play (designed runs: `rush_attempt` with no QB scramble and no two-point try). "Changed teams" means the NGS team differs between seasons; {f['ngs_team_filled_from_pbp']} NGS rows with no team are filled with the team the back carried for most that season.
- **Prediction:** next season comes from play-by-play for every back. The season-total yards model counts zero for a back who did not carry the ball; the per-carry model uses backs with 50+ carries next season, weighted by those carries. Models cluster standard errors by player; output in `models.txt`.
- **Contracts:** veteran RB deals (rookie deals dropped), at least 0.4% of the cap, one deal per back per signing year (a tag or tender and a long-term deal in the same year count once, as the longer deal), platform season = the NGS-qualified season before signing. Pay is APY as a share of that year's cap, priced in 2026 dollars.
- **Free agents:** end year from each player's Over The Cap contract history (extensions added; the active deal wins a same-year tie), checked against news; RYOE combines the {last - 1} and {last} NGS season rows. RYOE shrunk toward zero adds about {f['ryoe_shrink_k_carries']} carries of league-average play, set by the year-to-year r of RYOE per carry.

## Limits
- The pricing test is inconclusive, not a clean bill for the market. With {f['market_contracts']} contracts, the per-carry price gap between the two parts is ${f['price_per_carry_diff_musd']:.2f}M (95% interval ${f['price_per_carry_diff_ci'][0]:.2f}M to ${f['price_per_carry_diff_ci'][1]:.2f}M), and the smallest gap this sample would find 80% of the time is about ${f['price_per_carry_min_detectable_musd']:.2f}M per yard per carry. On the prediction side the gap is {f['predict_next_ypc_diff']:.2f} yards per carry ({f['predict_next_ypc_diff_ci'][0]:.2f} to {f['predict_next_ypc_diff_ci'][1]:.2f}), and the smallest detectable gap is about {f['predict_next_ypc_min_detectable']:.2f}. A real mispricing smaller than those would not show up here.
- Only qualified rushers have NGS season rows (about 50 a season), so backups and part-time backs are missing and the samples are small ({f['pairs']} back-to-back pairs, {f['changers_n']} of them team changes, {f['market_contracts']} contracts).
- Expected yards is the NFL's model. It sees the blockers and defenders at the handoff, not how well the line sustains its blocks, so some line play sits inside RYOE; and it reflects the back's role and usage, so some of the back sits inside expected yards.
- A contract buys several years, pass protection and receiving; receiving yards are controlled for, pass protection is not measured.
- Back-to-back pairs need two qualified seasons, so backs who lost the job are missing from the stability numbers (the season-total yards prediction counts them, with zero yards).
- Over The Cap end years miss fifth-year option years on older first-round deals (Christian McCaffrey's case), which is why every name was checked by hand.

## Files
`back_to_back_seasons.csv`, `rb_contracts_with_platform.csv`, `robustness_price_per_100_yards.csv`, `free_agents_{f['fa_class']}_rbs.csv`, `free_agents_{f['fa_class']}_rbs_no_ngs.csv`, `models.txt`, `findings.json`
"""



def _j(xs):
    xs = list(xs)
    return " and ".join(xs) if len(xs) <= 2 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _sgn(x, d=1, pct_=False):
    return f"{100 * x:+.{d}f}%" if pct_ else f"{x:+.{d}f}"


def _ci_pct(c, d=0):
    return f"{100 * c[0]:+.{d}f}% to {100 * c[1]:+.{d}f}%"


def _always(f):
    sets = [set(p for p, _ in v) for v in f['rule_versions'].values()]
    return sorted(set.intersection(*sets))


def draft_verdict(f):
    """Title wording follows the results: AV signal, money confirmation."""
    r = f["r37"]
    beat = [p for p in r if r[p]["av_ci"][0] > 0]
    money = [p for p in f["r37_apy_clear"]]
    both = [x["pos"] for x in f["inefficiencies"] if x["apy_clear"]]
    if both:
        return f"{_j(both)} beat or miss their slot in both career value and second-contract money"
    if beat and not both:
        return (f"late-round linemen beat their slot in career AV, but second-contract money does not clearly confirm it"
                if set(beat) & {"OT", "IOL", "IDL"} else f"{_j(beat)} beat their slot in career AV, but second-contract money does not clearly confirm it")
    return "no position clearly beats its slot"


def draft_value():
    f = F("10-draft-value")
    r = f["r37"]; cv = f["curve_cv"]; av = f["curve_av_at"]; st = f["curve_start_at"]; sc = f["curve_second_at"]; ap = f["curve_apy_at"]
    ine = f["inefficiencies"]; nx = f["next_signals"]
    pos_by_av = f["r37_by_av"]
    beat = [p for p in pos_by_av if r[p]["av_ci"][0] > 0]; short = [p for p in reversed(pos_by_av) if r[p]["av_ci"][1] < 0]
    def avs(p):
        x = r[p]; return f"{p} {_sgn(x['av_rel'], 0, True)} ({_ci_pct(x['av_rel_ci'])}, {x['picks']} picks)"
    def money(p):
        x = r[p]; return f"{p} {x['apy_surplus']:+.2f} points of cap a year ({x['apy_ci'][0]:+.2f} to {x['apy_ci'][1]:+.2f}, {_sgn(x['apy_rel'], 0, True)} vs slot)"
    def pp(x, k):
        return f"{100 * x[k]:+.1f} points ({100 * x[k + '_ci'][0]:+.1f} to {100 * x[k + '_ci'][1]:+.1f})"
    def ineff(x):
        p = x["pos"]; q = r[p]
        return (f"**{p}, {x['direction']}.** Career AV {_sgn(q['av_rel'], 0, True)} against the slot ({_ci_pct(q['av_rel_ci'])}); "
                f"became a starter {pp(q, 'start_over')}; earned a second contract {pp(q, 'second_over')}; "
                f"second-contract APY {q['apy_surplus']:+.2f} points of cap a year ({q['apy_ci'][0]:+.2f} to {q['apy_ci'][1]:+.2f}); "
                f"half-snap games in seasons 1-4 {q['snap_surplus']:+.1f} ({q['snap_ci'][0]:+.1f} to {q['snap_ci'][1]:+.1f}). "
                f"Same sign as the main result in {f['robust_sign_agree'][p]} of {f['robust_n']} versions of the test.")
    ex = f["examples"]
    exs = "; ".join(f"{e[1]} ({e[0]}, {e[2]} round {e[3]}, pick {e[4]}: {e[6]} Pro Bowl{'' if e[6] == 1 else 's'}, {e[7]} first-team All-Pro)" for e in ex)
    rb = r["RB"]; r1 = f["r1"]
    r1_money_short = [p for p in r1 if r1[p]["apy_ci"][1] < 0]
    r1_av_short = [p for p in r1 if r1[p]["av_ci"][1] < 0]; r1_av_beat = [p for p in r1 if r1[p]["av_ci"][0] > 0]
    sh = f["r37_by_sharpe"]
    return f"""# 10 Draft Value: {draft_verdict(f)}

**The question:** if the draft prices positions correctly, a pick at any position should return about what the average pick at the same slot returns. A position whose late-round picks beat their slot on more than one measure is being taken too late; one that falls short is being taken too early. My hypothesis going in was that the AV results would hold up in the money test. They did not: career AV and second-contract money rank the positions very differently, and only one money gap is clear.
**Inspired by:** Michael MacKelvie, [The Safest Pick is the Most Dangerous in the NFL]({YT}H8rolEibsPg) and [NFL Teams Know How To Draft - Why Don't They?]({YT}2Kdb2b0em-I).
**Data:** nflverse `draft_picks` (Pro Football Reference draft tables) for the {f['draft_classes']} drafts: {f['picks_all']:,} picks, {f['picks']:,} after dropping {f['specialists_dropped']} kickers, punters and long snappers and {f['unresolved_dropped']} picks whose generic position (DB, LB) could not be split; {f['picks_r37']:,} of them in rounds 3-7. Over The Cap contracts via nflverse for second contracts ({f['contract_classes']} classes, {f['picks_contract']:,} picks: Over The Cap lists every drafted player from 2011 on). nflverse snap counts for rookie-deal playing time ({f['snap_classes']} classes, {f['picks_snaps']:,} picks). The 2021 class is the cutoff: it has played five seasons, so careers are mostly observed; career AV is scaled to the class average so short careers are not punished for being short.
**Code:** [`projects/draft_value.py`](../../projects/draft_value.py)

## What I found
1. **The value of a pick falls steeply through round 1, then flattens.** On the smoothed curve, the top five picks expect {f['av_top5']:.0f} career AV on average, pick 32 {av['32']:.0f}, pick 100 {av['100']:.0f} and pick 200 {av['200']:.0f}: pick 32 keeps {100 * f['av_share_of_top5']['32']:.0f}% of a top-five pick's value, pick 100 {100 * f['av_share_of_top5']['100']:.0f}%. (Pick 1 alone, {av['1']:.0f}, rests on 16 players, so I anchor on the top five.) Round 1 alone loses {f['av_drop_r1']:.0f} AV; picks 64 to 250 together lose {f['av_drop_r3_7']:.0f}. In second-contract money the curve runs from {ap['10']:.1f}% of the cap a year at pick 10 to {ap['100']:.1f}% at pick 100 and {ap['250']:.2f}% at pick 250. The chance of becoming a starter falls from {100 * st['100']:.0f}% at pick 100 to {100 * st['250']:.0f}% at pick 250, and of earning a second contract worth 1%+ of the cap from {100 * sc['100']:.0f}% to {100 * sc['250']:.0f}%. Fit on all classes but one and scored on the class left out, the curve beats plain round averages for every outcome (career AV {cv['w_av_adj']['improvement_pct']:.1f}% lower squared error, money {cv['apy_pct']['improvement_pct']:.1f}%); most of the spread between players is not explained by the slot at all.
2. **In career AV, late-round linemen beat their slot; quarterbacks, tight ends, corners and receivers fall short.** Rounds 3-7, career AV against the curve at the same picks: {'; '.join(avs(p) for p in beat)}. Below: {'; '.join(avs(p) for p in short)}. {len(f['r37_av_clear'])} of 11 intervals clear zero, {len(f['r37_av_holm_clear'])} after correcting for testing 11 positions (Holm){'; ' + _j([p for p in f['r37_av_clear'] if p not in f['r37_av_holm_clear']]) + ' does not survive the correction' if set(f['r37_av_clear']) - set(f['r37_av_holm_clear']) else ''}. In picks, OT output sits about {r['OT']['picks_earlier']:.0f} picks earlier than where they were taken (95% interval {r['OT']['picks_earlier_ci'][0]:.0f} to {r['OT']['picks_earlier_ci'][1]:.0f}), IOL {r['IOL']['picks_earlier']:.0f} and IDL {r['IDL']['picks_earlier']:.0f}. In the round-by-round table, {f['grid_cells_r37_clear']} of {f['grid_cells_r37']} position-round cells in rounds 3-7 clear zero, where about {0.05 * f['grid_cells_r37']:.0f} would by chance.
3. **Second-contract money does not confirm the AV ranking, mostly because of quarterbacks and tight ends.** The money a player earned on his second deal, as a share of the cap, is the market's own price for him, so it measures position value the way teams pay for it. On it, only {_j(f['r37_apy_clear'])} clear{'s' if len(f['r37_apy_clear']) == 1 else ''} zero in rounds 3-7: {'; '.join(money(p) for p in f['r37_apy_clear'])}. Across the 11 positions the AV rank and the money rank correlate at {f['r37_rank_corr_av_apy']:.2f}, {f['r37_rank_corr_av_apy_no_qb']:.2f} without quarterbacks and {f['r37_rank_corr_av_apy_no_qb_te']:.2f} without quarterbacks and tight ends (11 points, so these are rough). Late-round quarterbacks are {_sgn(r['QB']['av_rel'], 0, True)} in AV but {_sgn(r['QB']['apy_rel'], 0, True)} in money (backups get paid; interval {r['QB']['apy_ci'][0]:+.2f} to {r['QB']['apy_ci'][1]:+.2f}), and tight ends are {_sgn(r['TE']['av_rel'], 0, True)} in AV while becoming starters {100 * r['TE']['start_over']:+.0f} points more often than their slot. Among the other positions the two measures mostly agree in direction, but only running backs are clear in money. AV gives linemen credit through games started and team offense, so part of the linemen's AV edge may be how AV is built.
4. **The three clearest inefficiencies, by a rule set before the results, hold in AV and only point the same way in contract money.** The rule: rounds 3-7 pooled, the AV interval clear of zero, second-contract APY with the same sign, ranked by the weaker of the two z-scores. {f['inefficiency_rule_n']} positions pass ({_j(x['pos'] for x in f['rule_passers'])}); the three strongest are below, and none of them clears zero in APY on its own. (1) {ineff(ine[0]) if len(ine) > 0 else ''} (2) {ineff(ine[1]) if len(ine) > 1 else ''} (3) {ineff(ine[2]) if len(ine) > 2 else ''} IDL's second-contract rate does clear zero, but its rookie-deal snap measure is below the slot: interior linemen rotate, so fewer of their games reach half the snaps, and on that measure the case for IDL is weaker. The list is fragile: {'; '.join(f"{k}: {_j(p for p, _ in v)}" for k, v in f['rule_versions'].items() if k != 'main')}. {_j(_always(f)) or 'No position'} {'is' if len(_always(f)) == 1 else 'are'} in the top three in all {len(f['rule_versions'])} versions. The late-round hits behind the "too late" groups include {exs}. Running backs miss the rule only because their AV interval reaches {rb['av_ci'][1]:+.2f} AV ({_ci_pct(rb['av_rel_ci'])} against the slot), a borderline miss; they are one of {sum(v == f['robust_n'] for v in f['robust_sign_agree'].values())} positions ({_j([p for p, v in f['robust_sign_agree'].items() if v == f['robust_n']])}) on the same side of the slot in all {f['robust_n']} versions of the test, and the only position clear in money under both the pick and the class bootstrap: {money('RB')}, and {pp(rb, 'start_over')} on becoming a starter.
5. **Risk and return: no late-round position is a safe bet.** MacKelvie's Sharpe ratio (mean surplus over its spread, rounds 3-7) is highest for {_j(sh[:3])} ({', '.join(f"{r[p]['sharpe']:+.2f}" for p in sh[:3])}) and lowest for {_j(sh[-2:])} ({', '.join(f"{r[p]['sharpe']:+.2f}" for p in sh[-2:])}). Even the best is small: a late-round pick's career AV spreads {f['r37_av_sd_all']:.1f} around the curve, and only {100 * f['share_beat_slot_all']:.0f}% of all late-round picks beat their slot (the average is pulled up by a few stars). The best positions raise that to {100 * min(v for v in f['share_beat_slot'].values() if v >= max(f['share_beat_slot'].values()) - 0.01):.0f}-{100 * max(f['share_beat_slot'].values()):.0f}% ({_j([p for p, v in f['share_beat_slot'].items() if v >= max(f['share_beat_slot'].values()) - 0.01])}); late-round quarterbacks beat it {100 * f['share_beat_slot']['QB']:.0f}% of the time.
6. **MacKelvie's "safe pick" claim partly holds in round 1.** He argues that "safe" first-round picks at non-premium positions (TE, S, LB, IOL, RB) are the riskiest for what they return. First-round picks at {_j(r1_money_short)} returned less second-contract money than their slot (RB {r1['RB']['apy_surplus']:+.2f}, LB {r1['LB']['apy_surplus']:+.2f}, S {r1['S']['apy_surplus']:+.2f} points of cap a year; each interval below zero), and first-round {_j(r1_av_short)} fell short in AV. First-round {_j(r1_av_beat)} beat their slot in AV ({r1['IOL']['av_surplus']:+.1f} AV, interval {r1['IOL']['av_ci'][0]:+.2f} to {r1['IOL']['av_ci'][1]:+.1f}), so not every non-premium position is a bad first-round bet. Round-1 cells hold {min(x['n'] for x in r1.values())} to {max(x['n'] for x in r1.values())} picks each, so these intervals are wide.

![Curve](pick_value_curve.png)
![Heatmap](surplus_heatmap.png)
![GM chart](gm_one_page.png)
![Hit rates](hit_rates.png)
![Risk and return](risk_return.png)

## Method
- **Outcomes.** Career AV is PFR's weighted career Approximate Value (`w_av`: 100% of a player's best season, 95% of the next, and so on), set to 0 for a pick who never played and scaled so each class has the pooled class mean (the 2021 class is scaled up {f['class_av_scale']['2021']:.2f}x, 2006 down to {f['class_av_scale']['2006']:.2f}x). "Became a starter": `seasons_started` (PFR's seasons as primary starter) of 1 or more. Second contract: the largest veteran deal (signed {f['second_window'][0]} to {f['second_window'][1]} years after the draft; rookie deals excluded) as APY share of the cap, 0 if none; "earned a second contract" means that deal is worth {100 * f['real_deal_cap_share']:.0f}%+ of the cap a year, about twice a veteran minimum. Rookie-deal snaps: games with half or more of the offense's or defense's snaps in seasons 1-4.
- **Positions.** The PFR draft label when it is specific (T, G, C, DT, CB, S...). Generic labels (DB, LB, OLB, DE, DL, OL) are split with the player's Over The Cap position, then his nflverse players position: DB becomes CB or S, a 3-4 outside linebacker who rushes becomes EDGE. Groups: QB, RB (with FB), WR, TE, OT, IOL, EDGE, IDL, LB, CB, S.
- **The curve.** A Gaussian kernel smoother in log pick (narrow at the top of the draft, wide late), then isotonic regression so the expected outcome never rises with the pick. The bandwidth for each outcome is the one with the lowest squared error when each class is left out in turn.
- **Value over the curve.** Each pick's outcome minus the curve at his pick; means by position and round. Intervals: 1,000 bootstrap samples that resample picks and refit the curve each time, so the curve's own uncertainty is in the interval. "Picks earlier" solves for the shift k that makes the curve, averaged over the position's actual picks moved k spots up, equal the position's mean outcome; it is capped at 200 picks either way, which the QB and TE intervals reach.
- **Sharpe ratio:** mean surplus divided by the standard deviation of surplus, per position, rounds 3-7, with bootstrap intervals.

## Limits
- AV is a crude value measure. It credits linemen through games started and team scoring, defenders partly through tackles and turnovers, and it values a starting guard and a starting edge rusher on scales that do not match what teams pay. That is why the money test exists, and where the two disagree I don't call it an inefficiency.
- Second-contract money is the market's price, which is not value either: it rewards positions teams pay (quarterbacks, edge rushers) and penalizes ones they don't (running backs), and it misses players who were cut but useful. It is only observable for the {f['contract_classes']} classes.
- Positions for generic labels use a player's later Over The Cap position, which can reflect a move after the draft. With the draft label alone ({f['label_only_picks']:,} picks; generic DBs dropped, outside linebackers counted as LB) the top three change (see finding 4).
- Surplus is measured against the average pick at the same slot, not against the player a team would have taken instead, and position mix by slot reflects how teams already draft.
- {f['grid_cells']} position-round cells are tested; with 95% intervals about 1 in 20 clears zero by chance, so single cells in the table should not be read alone.
- The rookie wage scale changed in 2011 and the 17-game season began in 2021; class scaling and the 2011-2021 version in the robustness table cover the first only partly.

## Files
`surplus_by_position_round.csv`, `rounds_3_7_summary.csv`, `rounds_3_7_by_position.csv`, `robustness_rounds_3_7.csv`, `pick_value_curve.csv`, `late_round_picks.csv`, `models.txt`, `findings.json`
"""


def stability_atlas():
    from report_meta import _kg, _kgci
    f = F("13-metric-stability-atlas")
    a = f["atlas"]; pr = f["predict_rest"]; q = f["qb_predict"]; ns = f["next_season"]; cx = f["repo_context"]
    tm = [r for r in a.values() if r["group"] in ("Offense", "Defense", "Special teams", "Team")]
    no_maj = f["team_no_majority_by_17"]
    lab = lambda m: a[m]["label"]
    def sh(m):
        r = a[m]
        return f"split-half r = {r['split_half_r']:.2f} ({r['split_half_ci'][0]:.2f} to {r['split_half_ci'][1]:.2f})"
    def shr(m):
        r = a[m]
        return f"{r['split_half_r']:.2f} ({r['split_half_ci'][0]:.2f} to {r['split_half_ci'][1]:.2f})"
    def kg(m):
        return f"{_kg(a[m])} games ({_kgci(a[m])})"
    def yy(m):
        r = a[m]
        return f"{r['yoy_r']:.2f} ({r['yoy_ci'][0]:.2f} to {r['yoy_ci'][1]:.2f})"
    beats = f["predict_beats_pd"]
    d_net = pr["net_epa"]["minus_point_diff"]
    lead5 = ("After 8 games, no metric beats point differential at predicting the rest of the season; net EPA per play ties it." if not beats else
             f"After 8 games, {', '.join(lab(b) for b in beats)} beat{'s' if len(beats) == 1 else ''} point differential at predicting the rest of the season.")
    cm = q["cpoe_minus_epa"]
    lead6 = ("For quarterbacks, early EPA per dropback predicts the rest of the season better than early CPOE." if cm[2] < 0 else
             "For quarterbacks, early CPOE predicts the rest of the season better than early EPA per dropback." if cm[1] > 0 else
             "For quarterbacks, early EPA per dropback and early CPOE predict the rest of the season about equally.")
    yb, ya = f["share_yoy_below_within"]
    pairs = len(f["off_vs_def_pairs"])
    cr = f["current_regress_share"]
    nearest = f["repo_context_nearest"].get("02_scorecard_split_half_r")
    fast = min((r for r in tm if r['k_games'] is not None), key=lambda r: r['k_games'])['metric']
    return f"""# 13 The Metric Stability Atlas: which numbers a club can trust, and after how many games

**The question:** A club reads dozens of team and player numbers every week. Some are mostly signal after a month; some are still mostly noise after a full season, and a staff that reacts to those is chasing luck. For {len(tm)} team numbers and {len(a) - len(tm)} player numbers, I measured how fast each one becomes signal within a season, how well it carries into the next season, and which early-season team numbers predict the rest of the season. Two earlier studies here found boards that do not repeat (the fourth-down team card, the pass-rusher sack board); this study asks the same question of everything else. It is the football twin of the [Reliability Atlas](https://github.com/IForSureI/Dylan-Fanelli-Baseball-Analytics-Portfolio/blob/main/reports/2026-reliability-atlas.md) in my baseball portfolio.
**Inspired by:** Michael MacKelvie, [Does Defense Win Championships...?]({YT}exOWLuFCkwg) (offense is more stable week to week than defense). The regression constant is the idea behind Russell Carleton's stabilization work in baseball.
**Data:** nflverse play-by-play {f['seasons']} regular seasons ({f['team_plays']:,} offensive plays, {f['team_seasons']} team-seasons; nflfastR EPA, success, CPOE, xpass and xYAC), FTN pressure charting via nflverse participation ({f['pressure_seasons'][0]}-{f['pressure_seasons'][-1]}), NFL Next Gen Stats weekly rushing (RYOE, 2018-{int(f['seasons'][-4:])}), Pro Football Reference weekly defense (pressures and sacks, 2018-{int(f['seasons'][-4:])}), snap counts and players, all via [nflverse](https://github.com/nflverse/nflverse-data), pulled {f['pulled'].get(f"pbp_{f['current_season']}.parquet", '')}. The {f['current_season']} season (through Week {f['through_week']}) is left out of every estimate and used only for the current-season table. Not measured: {' '.join(f'{k}, because {v}.' for k, v in f['dropped'].items())}
**Code:** [`projects/metric_stability_atlas.py`](../../projects/metric_stability_atlas.py)

## What I found
1. **Offense numbers settle faster than defense numbers.** Across the {pairs} offense and defense pairs, the offensive version is more reliable over a full season in {f['off_more_reliable_pairs']}. The median team number is half signal after {f['median_k_games']['Offense']:.1f} games on offense and {f['median_k_games']['Defense']:.1f} on defense. Offense EPA per play is half signal after {kg('off_epa')} and {100 * a['off_epa']['rel_full_season']:.0f}% signal over 17 games; defense EPA per play allowed takes {kg('def_epa')} and reaches {100 * a['def_epa']['rel_full_season']:.0f}%. The fastest team number to settle is {lab(fast).lower()}, half signal after {kg(fast)}{'; it is a choice, not a result' if fast == 'off_proe' else ''}. Point differential is half signal after {kg('res_point_diff')}, win % after {kg('res_win_pct')}.
2. **Pressure settles; sacks, takeaways, fumbles, red-zone and field-goal rates mostly do not.** A defense's pressure rate (FTN charting, {f['pressure_seasons'][0]}-{f['pressure_seasons'][-1]} only, so a wide interval) is half signal after {kg('def_pressure_rate')}; its sack rate after {kg('def_sack_rate')}. Interceptions per dropback take {kg('def_int_rate')}. Fumbles recovered per play, red-zone TD rate allowed and field-goal rate are close to pure noise within a season: {sh('def_fumble_lost_rate')}, {shr('def_rz_td')} and {shr('st_fg_pct')}. {len(no_maj)} of {len(tm)} team numbers are still less than half signal after a full 17-game season.
3. **For players, usage settles within a few games; receiver and running back efficiency takes more than a season.** Target share is half signal after {kg('wr_tgt_share')}, receiver aDOT after {kg('wr_adot')} and a pass rusher's pressures per snap after {kg('pr_pressure_rate')}. Quarterbacks sit in between: EPA per dropback {kg('qb_epa')}, CPOE {kg('qb_cpoe')}, interception rate {kg('qb_int_rate')}. Per touch, receiver EPA per target takes {kg('wr_epa_tgt')}, YAC over expected per catch {kg('wr_yacoe')}, rusher EPA per carry {kg('rb_epa')} and RYOE per carry {kg('rb_ryoe')}, all past one season of a starter's volume.
4. **{yb} of {ya} numbers repeat less from one season to the next than within a season.** Offense EPA per play is {100 * a['off_epa']['rel_full_season']:.0f}% signal within a season but repeats at year-to-year r = {yy('off_epa')}; defense EPA per play {100 * a['def_epa']['rel_full_season']:.0f}% against {yy('def_epa')}. Rosters, schemes and health change, so a full season is an upper bound on what carries over. The numbers that carry best are usage: target share {yy('wr_tgt_share')}, receiver aDOT {yy('wr_adot')} and pass-rusher pressures per snap {yy('pr_pressure_rate')}.
5. **{lead5}** Over {pr['_n']} team-seasons, the first 8 games' point differential correlates with the rest of the season's at r = {pr['res_point_diff']['r_rest_pd']:.2f} ({pr['res_point_diff']['r_rest_pd_ci'][0]:.2f} to {pr['res_point_diff']['r_rest_pd_ci'][1]:.2f}); net EPA per play at {pr['net_epa']['r_rest_pd']:.2f} ({pr['net_epa']['r_rest_pd_ci'][0]:.2f} to {pr['net_epa']['r_rest_pd_ci'][1]:.2f}), a difference of {d_net[0]:+.3f} ({d_net[1]:+.3f} to {d_net[2]:+.3f}). Offense EPA per play gives {pr['off_epa']['r_rest_pd']:.2f} and defense EPA per play {pr['def_epa']['r_rest_pd']:.2f}; special teams numbers give about zero. Out of sample (fit {pr['_train']}, tested {pr['_test']}), point differential alone explains {100 * pr['_oos_r2_pd_alone']:.1f}% of rest-of-season point differential, adding net EPA per play {100 * pr['_oos_r2_pd_epa']:.1f}%, and adding net success rate too {100 * pr['_oos_r2_pd_epa_sr']:.1f}%. Game by game from week 1 to 12, the two never differ by more than {f['week_curve_max_abs_gap']:.2f} in r. Into next season, point differential carries at r = {ns['res_point_diff'][0]:.2f} ({ns['res_point_diff'][1]:.2f} to {ns['res_point_diff'][2]:.2f}) and net EPA per play at {ns['net_epa'][0]:.2f} ({ns['net_epa'][1]:.2f} to {ns['net_epa'][2]:.2f}).
6. **{lead6}** In {q['n']} quarterback-seasons ({q['qbs']} quarterbacks, 150+ dropbacks before and after), Weeks 1-9 EPA per dropback correlates with Weeks 10+ EPA per dropback at r = {q['qb_epa']['r']:.2f} ({q['qb_epa']['ci'][0]:.2f} to {q['qb_epa']['ci'][1]:.2f}), success rate at {q['qb_sr']['r']:.2f}, CPOE at {q['qb_cpoe']['r']:.2f} ({q['qb_cpoe']['ci'][0]:.2f} to {q['qb_cpoe']['ci'][1]:.2f}); the CPOE-minus-EPA gap is {cm[0]:+.2f} ({cm[1]:+.2f} to {cm[2]:+.2f}). Out of sample, EPA per dropback alone explains {100 * q['qb_epa']['oos_r2']:.1f}% of the rest, CPOE alone {100 * q['qb_cpoe']['oos_r2']:.1f}%, and the two together {100 * q['oos_r2_epa_cpoe']:.1f}%. Season to season, CPOE repeats at {yy('qb_cpoe')} and EPA per dropback at {yy('qb_epa')}.
7. **The regression rules hold out of sample.** Each metric's k was fit on the earlier seasons ({f['train']} for play-by-play numbers; the first half of the seasons for FTN, NGS and PFR numbers) and used to forecast each team's or player's even-week value from its odd-week value in the later seasons. The regressed forecast beat the raw odd-week number for {f['oos_shrunk_beats_raw']} of {f['oos_metrics']} metrics and the league mean for {f['oos_shrunk_beats_mean']}; its median squared error was {100 * f['oos_median_mse_ratio_vs_raw']:.0f}% of the raw number's and {100 * f['oos_median_mse_ratio_vs_mean']:.0f}% of the league mean's. The reliability k predicts and the slope actually seen line up at r = {f['oos_calibration_r']:.2f} across metrics (mean gap {f['oos_mean_abs_slope_gap']:.3f}).
8. **Earlier boards in this portfolio sit at the noisy end of the atlas.** The fourth-down team card in study 02 repeats at odd vs even weeks r = {cx['02_scorecard_split_half_r']:.2f}, about where {nearest[1].lower()} sits here (split-half r = {nearest[2]:.2f}). Study 03 found a rusher's EPA per sack does not repeat (year-to-year r = {cx['03_epa_per_sack_yoy_r']:.2f}); here a rusher's sacks per snap repeat at {yy('pr_sack_rate')} and pressures per snap at {yy('pr_pressure_rate')}, so the count is a skill and the timing of the sacks is not. Study 05's returner rating repeats at r = {cx['05_returner_split_half_r']:.2f}, like the noisiest numbers in this table.
9. **{f['current_season']} through Week {f['through_week']}: regress offense EPA about {100 * cr['off_epa']:.0f}%, defense EPA about {100 * cr['def_epa']:.0f}%.** With {f['current_games_range'][0]} to {f['current_games_range'][1]} games played, the median team's net EPA per play should be pulled {100 * cr['net_epa']:.0f}% of the way to the league mean and its point differential {100 * cr['res_point_diff']:.0f}%. Regressing does not reorder teams on one number (every team has about the same sample), but it does change how far apart they are. Point differential and regressed net EPA put {f['current_point_diff_vs_net_epa_rank_moves_3plus']} of {f['current_table_teams']} teams three or more places apart, and finding 5 says the two forecast the rest of the season about equally, so for those teams the honest answer is in between. `teams_{f['current_season']}_regressed.csv` has every team.

![Team atlas](team_atlas.png)
![Player atlas](player_atlas.png)
![Within vs across](within_vs_across.png)
![Prediction](predict_rest.png)
![Week curve](week_curve.png)
![Out of sample](oos_check.png)

## Method
- **Units and trials.** Every number is a ratio of sums over games: EPA per play is total EPA over plays, sack rate is sacks over dropbacks, target share is a receiver's targets over his team's targets in the games he was targeted, pressures per 100 snaps are PFR pressures over defensive snaps. A trial is the denominator (plays, dropbacks, targets, carries, snaps, games). Scrimmage plays exclude two-point tries; dropbacks are nflfastR's `pass` flag (passes, sacks, scrambles); designed runs are `rush`. Explosive means a 10+ yard run or a 20+ yard dropback. Red-zone trips are drives with a snap at the opponent's 20 or closer. Pass rate over expected uses neutral plays (first and second down, win probability 20-80%, outside the last two minutes of a half). Special teams EPA is the team's side of every kickoff, punt, field goal and extra point. Players qualify by season volume: quarterbacks 200+ dropbacks (150+ attempts for CPOE, aDOT and interception rate), WR and TE 50+ targets (35+ catches for YAC over expected), RBs 100+ designed runs (100+ NGS carries for RYOE), edge and interior defenders 300+ defensive snaps; each half of a split needs a minimum too (both are in `atlas.csv`).
- **Split-half reliability.** Each unit-season's games are shuffled and split into two halves, {f['n_splits']} times. The two halves are correlated across units after subtracting each season's league mean, so a league-wide trend (passing EPA rising since 2006) is not counted as signal. Each half must reach a minimum sample. The odd vs even week split is reported as a check.
- **Regression constant.** Under the classical model, a sample of n trials has reliability n / (n + k). A split-half r measured on halves of n trials gives k; "half signal" is n = k. Converting k to games uses the median per-game volume of a qualified team or player.
- **Year to year.** The full season against the next, same team or player, both seasons qualified, seasons centred.
- **Prediction.** Teams: each number over the first 8 games against point differential per game and win % over games 9 on, every team-season {f['seasons']}; fit {pr['_train']}, tested {pr['_test']}. Quarterbacks: Weeks 1-9 against Weeks 10+, 150+ dropbacks in each.
- **Intervals.** Split-half intervals resample whole teams or players ({f['boot_split']} draws over 20 of the splits); year-to-year and prediction intervals resample teams or players ({f['boot_r']:,} draws), so a club's repeat seasons are not treated as independent.

## Limits
- The k model assumes a fixed true level within a season. Injuries, trades, quarterback changes and scheme changes break that, so k is an average across teams, not a rule for a team that just lost its quarterback.
- Opponents differ between halves, so schedule strength counts as noise here. That is right for forecasting, but it means a team's reliable number still includes who it played.
- Player samples are regulars only (playing-time minimums). A narrower spread of talent lowers reliability, and players who lost the job are missing from the year-to-year pairs.
- Pressure rates use FTN charting for {f['pressure_seasons'][0]}-{f['pressure_seasons'][-1]} only ({a['def_pressure_rate']['unit_seasons']} team-seasons, {a['def_pressure_rate']['yoy_pairs']} year-to-year pairs), so their intervals are wide. The earlier participation pressure field comes from a different source and leaves sacks out, so it was not mixed in.
- Pass-rusher rates are per defensive snap, not per pass-rush snap (not public), so a rusher used mostly on passing downs looks better and part of the stability is his role. Target share counts games in which the receiver was targeted, not every game he played.
- RYOE comes from NGS weekly rows, which list a back only in games where NGS reports him, so it covers fewer games than play-by-play.
- Yards per route run and pass-rush win rate are not measured: no public per-player routes or pass-rush snaps.
- EPA, CPOE, xpass and xYAC are nflfastR model outputs; nflverse revises past seasons now and then, which moves these numbers slightly.
- r = {pr['res_point_diff']['r_rest_pd']:.2f} after 8 games still leaves most of the rest of the season unexplained.

## Files
`atlas.csv`, `regression_guide.csv`, `predict_rest_of_season.csv`, `teams_<season>_regressed.csv`, `findings.json`
"""


REPORTS = [("01-flag-audit", flag_audit), ("02-fourth-down-bot", fourth), ("03-sack-leverage", sacks),
           ("04-luck-index", luck), ("05-kickoff-value", kickoff), ("06-pass-run", passrun), ("07-box-score-tax", box_score_tax), ("08-yac-tax", yac_tax),
           ("09-run-game-value", run_game_value), ("10-draft-value", draft_value), ("11-turnovers-forced", turnovers_forced),
           ("12-backup-qb-value", backup_qb_value), ("13-metric-stability-atlas", stability_atlas)]


UPCOMING = [("09", "Run Game Value", "How much of a running back's production is his, and do contracts pay for that part?"),
            ("10", "Draft Value", "In rounds 3-7, which positions return the most value per pick?"),
            ("11", "Turnovers Forced", "Do defenses that force turnovers keep doing it, and does a takeaway-heavy year fool people?"),
            ("12", "Backup QB Value", "What is a good backup quarterback worth, in expected wins and in cap dollars?")]


def _html_badge(md):
    alt, url = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", md).groups()
    return f'<img src="{url}" alt="{alt}">'


def _n_tests():
    return sum((ROOT / "tests" / p.name).read_text().count("\ndef test_") for p in (ROOT / "tests").glob("test_*.py"))


SNIP = "2026-in-season-snippets"
WEB = "https://iforsurei.github.io/NFL-Analytics/snippets.html"


def _press(d):
    lo, hi = d["corr_ci"]
    r = d["corr_press_epa"]
    if lo < 0 < hi:
        return (f"So far there is no clear link between hitting the QB and EPA allowed per dropback (r = {r:.2f}, 95% interval {lo:.2f} to {hi:.2f} on 32 teams). "
                "The proxy counts only sacks and hits, so this says little about pressure itself.")
    return (f"Defenses that hit the QB more allow {'less' if r < 0 else 'more'} per dropback (r = {r:.2f}, 95% interval {lo:.2f} to {hi:.2f}), with a wide spread around the line.")


def snippets():
    """README for the in-season snippets folder; every number comes from its findings.json."""
    f = F(SNIP)
    w = f"Weeks {f['weeks'][0]}-{f['weeks'][1]}"
    q, rb, t, pr, rc, d = (f["qb_epa_cpoe"], f["rb_success"], f["team_tiers"], f["early_down_proe"],
                          f["receiver_share"], f["defense_pressure"])
    nm = lambda r: f"{r['name']} ({r['team']})"
    top = q["top3_epa"]
    r1 = rb["top5"]
    tt = t["top5_net"]
    rw = rc["top5_wopr"][0]
    a7, r8, y9, d10, p11, k12 = (f["qb_adot_yac"], f["receiver_epa_adot"], f["yac_over_expected"], f["defense_run_pass"],
                                 f["pass_rush_leaders"], f["kicker_fgoe"])
    pp = list(pr["most_pass_happy"].items())
    rh = list(pr["most_run_heavy"].items())
    return f"""# 2026 In-Season Snippets

Twelve quick charts on the season in progress, across positions, the kind a staff looks at on a Monday. Same data and code standard as the studies; lighter write-ups. Through **{w} of {f['season']}** (regular season, completed weeks only; {f['plays']:,} plays). Rebuilt on every weekly refresh.

**Interactive version:** [every chart on one page]({WEB}), where hovering (or tapping) any player or team opens the breakdown: a quarterback's efficiency by down and by throw depth, a back's success by down, a receiver's role and value by depth, a team's offense and defense split into run and pass, a pass rusher's and every team's week by week, a kicker's makes by distance.

| | |
|---|---|
| <img src="qb_epa_cpoe.png" width="100%"> | <img src="rb_success.png" width="100%"> |
| <img src="team_tiers.png" width="100%"> | <img src="early_down_proe.png" width="100%"> |
| <img src="receiver_share.png" width="100%"> | <img src="defense_pressure.png" width="100%"> |
| <img src="qb_adot_yac.png" width="100%"> | <img src="receiver_epa_adot.png" width="100%"> |
| <img src="yac_over_expected.png" width="100%"> | <img src="defense_run_pass.png" width="100%"> |
| <img src="pass_rush_leaders.png" width="100%"> | <img src="kicker_fgoe.png" width="100%"> |

## What each one says

1. **QB Efficiency: EPA vs. CPOE** ([chart](qb_epa_cpoe.png)). {nm(top[0])} leads in EPA per dropback ({top[0]['epa']:+.3f}), ahead of {nm(top[1])} ({top[1]['epa']:+.3f}). Accuracy and efficiency move together this year (r = {q['corr_epa_cpoe']:.2f}, 95% interval {q['corr_ci'][0]:.2f} to {q['corr_ci'][1]:.2f}, across {q['n_qbs']} QBs with 150+ dropbacks).
2. **Running Back Success Rate** ([chart](rb_success.png)). {r1[0]['rusher_player_name']} ({r1[0]['team']}) leads the {rb['n_qualified']} backs with 60+ carries at {pct(r1[0]['success'], 1)} of runs gaining positive EPA, ahead of {r1[1]['rusher_player_name']} ({r1[1]['team']}, {pct(r1[1]['success'], 1)}) and {r1[2]['rusher_player_name']} ({r1[2]['team']}, {pct(r1[2]['success'], 1)}). The RB average is {pct(rb['rb_average_success'], 1)}. On {r1[0]['carries']} carries the leader's 95% interval runs {pct(rb['leader_success_ci'][0])} to {pct(rb['leader_success_ci'][1])}, and only {rb['top30_clear_of_average']} of the top 30 are clearly above average, so the order inside the list is mostly noise this early. Success rate mixes a back's work with his blocking; [study 09](../09-run-game-value/) splits the two.
3. **2026 Team Tiers** ([chart](team_tiers.png)). Best net EPA per play: {tt[0]['team']} ({tt[0]['net']:+.3f}), {tt[1]['team']} ({tt[1]['net']:+.3f}), {tt[2]['team']} ({tt[2]['net']:+.3f}).
4. **Early-Down Pass Rate Over Expected** ([chart](early_down_proe.png)). {pp[0][0]} throws {100 * pp[0][1]:+.1f} points over expectation in neutral early downs; {rh[-1][0]} sits at {100 * rh[-1][1]:+.1f}. Teams that throw more than expected also have the better offenses so far (r = {pr['corr_proe_off_epa']:.2f} with offensive EPA per play, 95% interval {pr['corr_ci'][0]:.2f} to {pr['corr_ci'][1]:.2f} on 32 teams). [Study 06](../06-pass-run/) finds the same direction across {F('06-pass-run')['team_seasons_pooled']} team-seasons, at a smaller r = {F('06-pass-run')['team_corr_pooled'][0]:.2f}. It is a correlation: good passing teams choose to pass.
5. **Receiver Roles: Targets vs. Air Yards** ([chart](receiver_share.png)). {rw['receiver_player_name']} ({rw['team']}) carries the league's biggest role: {pct(rw['tgt_share'])} of targets and {pct(rw['air_share'])} of air yards (WOPR {rw['wopr']:.2f}). Points above the dashed line are used downfield; points below it are volume options on shorter throws.
6. **Pass Defense: Pressure vs. Results** ([chart](defense_pressure.png)). {_press(d)}

7. **Where QB Yards Come From** ([chart](qb_adot_yac.png)). {a7['most_yac'][0]['name']} ({a7['most_yac'][0]['team']}) gets {pct(a7['most_yac'][0]['yac_share'])} of his passing yards after the catch on a {a7['most_yac'][0]['adot']:.1f}-yard average depth of target. The shorter the throws, the bigger the YAC share (r = {a7['corr_adot_yac_share']:.2f}, 95% interval {a7['corr_ci'][0]:.2f} to {a7['corr_ci'][1]:.2f}), so a high YAC share is a style, not a skill by itself.
8. **Receivers: Role vs. Value** ([chart](receiver_epa_adot.png)). Among the {r8['n']} most-targeted receivers, {r8['top5_epa_per_target'][0]['receiver_player_name']} ({r8['top5_epa_per_target'][0]['team']}) adds the most per target ({r8['top5_epa_per_target'][0]['epa']:+.2f} EPA on a {r8['top5_epa_per_target'][0]['adot']:.1f}-yard depth). Deeper roles earn somewhat more per target (r = {r8['corr_adot_epa']:.2f}, 95% interval {r8['corr_ci'][0]:.2f} to {r8['corr_ci'][1]:.2f}), so compare a receiver with others at his depth.
9. **YAC Over Expected per Catch** ([chart](yac_over_expected.png)). {y9['top5'][0]['receiver_player_name']} ({y9['top5'][0]['team']}) gains {y9['top5'][0]['yacoe']:+.2f} yards after the catch beyond what the nflverse xYAC model expects per reception, then {y9['top5'][1]['receiver_player_name']} ({y9['top5'][1]['team']}, {y9['top5'][1]['yacoe']:+.2f}). The minimum is {y9['min_catches']} catches, which is thin: the leader's 95% interval is {y9['leader_ci'][0]:+.2f} to {y9['leader_ci'][1]:+.2f}, and {y9['top30_clear_of_league']} of the top 30 {'is' if y9['top30_clear_of_league'] == 1 else 'are'} clearly above the league mean. [Study 08](../08-yac-tax/) uses full seasons for this reason.
10. **Defense: Run Stopping vs. Pass Defense** ([chart](defense_run_pass.png)). Best run defense by EPA per run allowed: {", ".join(list(d10['best_run_d'])[:3])}; best pass defense: {", ".join(list(d10['best_pass_d'])[:3])}. The two go together loosely (r = {d10['corr_run_pass']:.2f}, 95% interval {d10['corr_ci'][0]:.2f} to {d10['corr_ci'][1]:.2f}).
11. **Pass Rush Leaders** ([chart](pass_rush_leaders.png)). {p11['top5'][0]['name']} ({p11['top5'][0]['team']}) has a sack or QB hit on {p11['top5'][0]['events']} plays, ahead of {' and '.join(r['name'] + ' (' + r['team'] + ')' for r in p11['top5'][1:] if r['events'] == p11['top5'][1]['events'])} with {p11['top5'][1]['events']} each. [Study 07](../07-box-score-tax/) showed hits and pressures predict future sacks better than sacks do, which is why this counts both.
12. **Kickers: FG Points Over Expected** ([chart](kicker_fgoe.png)). {k12['top3'][0]['kicker_player_name']} ({k12['top3'][0]['team']}, {k12['top3'][0]['made']}-{k12['top3'][0]['att']}) is {k12['top3'][0]['fgoe_pts']:+.1f} points above what an average kicker makes from the same distances; the expected rate comes from a distance-and-roof model fit on {k12['model_kicks']:,} kicks from 2022-25. An average kicker would land within about {k12['leader_chance_band_pts']:.1f} points of zero on those same kicks 95% of the time, and {k12['outside_chance_band']} of the {k12['n']} kickers with {k12['min_attempts']}+ attempts sit outside their own band. Read this as who has made their kicks, not who is the better kicker.

## Method notes

- Data: [nflverse](https://github.com/nflverse/nflverse-data) play-by-play (EPA, CPOE, xpass from the nflfastR models) and nflverse team colors. Teams are drawn as color-coded markers with abbreviations.
- A week counts once all of its games are in the file; a week in progress is left out.
- Dropbacks include sacks and scrambles; two-point tries and penalty no-plays are excluded.
- Field-goal model: logistic regression on distance, distance squared and a dome flag (regular seasons 2022-25). Blocked kicks count as misses.
- Pressure proxy = sack or QB hit. Play-by-play has no hurries, so this undercounts pressure; treat it as a rate comparison between teams, not a pressure rate.
- Early-down PROE: 1st and 2nd down, win probability 20-80%, outside the last two minutes of each half.
- Receiver shares are computed over the games each player appeared in (so injuries don't shrink them).
- Small samples: part of a season is early. These are snapshots, not projections. Rankings use minimum samples (150 dropbacks, 60 carries, 25 catches, 8 field-goal attempts) and most gaps inside a list are within noise.
- Correlation intervals are 95%, from resampling the players or teams on the chart 2,000 times. With 32 teams they are wide.
- Nothing here is adjusted for opponent or game script.

## Reproduce

```bash
python -m projects.in_season_snippets --refresh   # re-downloads the season in progress
```

Code: [`projects/in_season_snippets.py`](../../projects/in_season_snippets.py). Numbers: [`findings.json`](findings.json).
"""


def snippets_section():
    p = R / SNIP / "findings.json"
    if not p.exists():
        return ""
    f = F(SNIP)
    figs = ["qb_epa_cpoe", "team_tiers", "early_down_proe", "receiver_share", "rb_success", "defense_pressure"]
    cells = "".join(f'<td width="33%"><a href="reports/{SNIP}/"><img src="reports/{SNIP}/{x}.png" width="100%"></a></td>' for x in figs[:3])
    cells2 = "".join(f'<td width="33%"><a href="reports/{SNIP}/"><img src="reports/{SNIP}/{x}.png" width="100%"></a></td>' for x in figs[3:])
    return (f"\n## 2026 in-season snippets\n\nTwelve quick charts on the season in progress, through Weeks {f['weeks'][0]}-{f['weeks'][1]}: "
            f"QB, running back, receiver, pass rusher, defense, kicker and team views. "
            f"[See them all](reports/{SNIP}/). "
            f"**Hover for the breakdown:** the [interactive version]({WEB}) opens every player's and team's numbers by down, by depth and week by week.\n\n<table><tr>{cells}</tr><tr>{cells2}</tr></table>\n")


WDB = "2026-weekly-database"


def _strength(r):
    """Words for a split-half r with its 95% interval."""
    v, lo, hi = r
    if lo > 0.45:
        return "repeats strongly"
    if lo > 0.3:
        return "repeats"
    if lo > 0:
        return "repeats weakly"
    return "does not clearly repeat"


def weekly_db():
    """README for the weekly database folder; every number comes from its findings.json."""
    f = F(WDB)
    w = f"Weeks {f['weeks'][0]}-{f['weeks'][1]}"
    lw = f"Weeks {f['last_weeks'][0]}-{f['last_weeks'][1]}"
    ex, rz, td, fm, ft, rp = f["explosive"], f["red_zone"], f["third_down"], f["form"], f["form_test"], f["repeatability"]
    r = rp["r"]
    t3 = lambda x: f"{x['team']} ({100 * x['third_oe']:+.1f} per 100, {pct(x['third_rate'])} of {x['third_att']})"
    rzt = lambda x: f"{x['team']} ({x['rz_td']} of {x['rz_trips']}, {pct(x['rz_td_rate'])})"
    fmt_r = lambda k: f"r = {r[k][0]:.2f}, 95% interval {r[k][1]:.2f} to {r[k][2]:.2f}"
    ranked = sorted(r.items(), key=lambda kv: -kv[1][0])
    lab = rp["labels"]
    EXPLOSIVE_PASS, EXPLOSIVE_RUN = f["explosive"]["cutoffs"]
    rep_rows = "\n".join(f"| {lab[k]} | {v[0]:.2f} | {v[1]:.2f} to {v[2]:.2f} | {_strength(v)} |" for k, v in ranked)
    xp = f["explosive_players"]
    gap = ft["gap"]
    blend = ("the best mix puts no weight on the last four weeks beyond what the season-to-date number already holds"
             if ft["blend_weight_last4"] == 0 else f"the best mix puts {pct(ft['blend_weight_last4'])} of the weight on the last four weeks")
    return f"""# 2026 Weekly Database

Every game of the season as rows: one per team per game and one per player per game, rebuilt on every weekly refresh, with five views a staff would pull on a Monday. Before ranking anyone I test which of these weekly numbers carry over, on {rp['team_seasons']} team-seasons from 2022-25. Through **{w} of {f['season']}** (regular season, completed weeks only; {f['plays']:,} plays).

| | |
|---|---|
| <img src="what_repeats.png" width="100%"> | <img src="recent_form.png" width="100%"> |
| <img src="explosive_plays.png" width="100%"> | <img src="third_down_oe.png" width="100%"> |
| <img src="red_zone_td.png" width="100%"> | |

## What I found

1. **Efficiency and style repeat; red-zone touchdown rate and turnover margin barely do.** Split by odd and even weeks of the same team-season, offensive EPA per play ({fmt_r('off_epa')}) and early-down pass rate over expected ({fmt_r('neutral_proe')}) hold up, and so does the offense's explosive-play rate ({fmt_r('off_explosive')}). Red-zone touchdown rate ({fmt_r('rz_td_rate')}) and turnover margin ({fmt_r('turnover_margin_pg')}) are close to noise inside a season. Defense repeats less than offense ({fmt_r('def_epa')}). ([chart](what_repeats.png))
2. **The season to date predicts the next month better than the last four weeks do.** Across every cut from Week {ft['cuts'][0]} to Week {ft['cuts'][1]} of 2022-25 ({ft['pairs']:,} team-cuts), net EPA per play over the season so far correlates r = {ft['r_season_to_date']:.2f} with the next four weeks; the last four weeks alone give r = {ft['r_last4']:.2f} (gap {gap[0]:+.2f}, 95% interval {gap[1]:+.2f} to {gap[2]:+.2f}). Fit on 2022-23, {blend}; on 2024-25 the season-to-date number gives r = {ft['test_r_season_to_date']:.2f} against {ft['test_r_last4']:.2f} for the last four weeks. Hot and cold streaks are worth a look, not a re-rating.
3. **Recent form in 2026 ({lw}).** Biggest rise over the season-to-date line: {", ".join(f"{x['team']} ({x['change']:+.3f})" for x in fm['hottest'])}. Biggest drop: {", ".join(f"{x['team']} ({x['change']:+.3f})" for x in fm['coldest'])}. By finding 2, read these as questions for the film, not as the new level. ([chart](recent_form.png))
4. **Explosive plays.** {ex['top5_off'][0]['team']} leads with {pct(ex['top5_off'][0]['off_explosive'], 1)} of plays going for {EXPLOSIVE_PASS}+ yards through the air or {EXPLOSIVE_RUN}+ on the ground, then {ex['top5_off'][1]['team']} ({pct(ex['top5_off'][1]['off_explosive'], 1)}) and {ex['top5_off'][2]['team']} ({pct(ex['top5_off'][2]['off_explosive'], 1)}); the league rate is {pct(ex['league_off'], 1)}. {ex['top5_def'][0]['team']} allows the fewest ({pct(ex['top5_def'][0]['def_explosive'], 1)}). Explosive rate tracks offensive EPA closely this year (r = {ex['corr_with_off_epa']:.2f}). The most explosive players: {", ".join(f"{x['player']} ({x['team']}, {x['explosive']})" for x in xp[:3])}. ([chart](explosive_plays.png))
5. **Third downs over expected.** Expected conversions come from yards to go alone ({pct(td['expected_by_ytg']['1'])} at 3rd-and-1, {pct(td['expected_by_ytg']['5'])} at 3rd-and-5, {pct(td['expected_by_ytg']['10'])} at 3rd-and-10, fit on {td['model_third_downs']:,} third downs from 2022-25). Best: {", ".join(t3(x) for x in td['top5'][:3])}. Worst: {", ".join(t3(x) for x in td['bottom3'])}. It repeats only weakly ({fmt_r('third_oe')}), so a team well above expected is more likely to drift back than to stay. ([chart](third_down_oe.png))
6. **Red-zone touchdown rate.** The league turns {pct(rz['league'])} of {rz['trips']:,} trips into touchdowns. Best: {", ".join(rzt(x) for x in rz['top5'][:3])}. Worst: {", ".join(rzt(x) for x in rz['bottom3'])}. With almost no repeatability inside a season (finding 1), the ends of this list are where I would expect the most regression. ([chart](red_zone_td.png))

## The tables

| File | Rows | One row per | Holds |
|---|---|---|---|
| [`team_week.csv`](team_week.csv) | {f['rows']['team_week']:,} | team per game, regular seasons {f['rows']['seasons'][0]}-{f['rows']['seasons'][1]} | points for and against; plays, EPA and success; dropbacks; explosive plays (pass and run); turnovers; sacks taken; neutral early-down plays and pass over expected; third-down attempts, conversions and expected conversions; red-zone trips and touchdowns; the same columns for the defense with a `def_` prefix |
| [`player_week.csv`](player_week.csv) | {f['rows']['player_week']:,} | player per game, {f['season']} | passing (dropbacks, attempts, completions, yards, TD, INT, sacks, EPA, CPOE), rushing (carries, yards, TD, EPA, successes, 10+ yard runs) and receiving (targets, catches, yards, TD, air yards, EPA, 20+ yard catches) |

Every rate on this page is a sum of these columns divided by another, so any split (home and away, a date range, a division) is one query away. [`sql/05_weekly_form.sql`](../../sql/05_weekly_form.sql) builds the season and last-four-week table straight from `team_week.csv` with DuckDB.

## Method

- Data: [nflverse](https://github.com/nflverse/nflverse-data) play-by-play (EPA and expected pass rate from the nflfastR models) and nflverse schedules. A week counts once all of its games are in the file.
- Plays: runs and dropbacks (sacks and scrambles included) with an EPA value; two-point tries and no-plays out.
- Explosive: a dropback gaining {EXPLOSIVE_PASS}+ yards or a run gaining {EXPLOSIVE_RUN}+.
- Red-zone trip: a drive with at least one snap inside the opponent's 20; it scores when the drive ends in an offensive touchdown.
- Third downs over expected: a logistic regression of conversion (first down or touchdown) on log yards to go and a 3rd-and-1 flag, fit on 2022-25 regular-season third downs and applied unchanged to 2026. A conversion by penalty on a no-play is not counted.
- Early-down pass rate over expected: 1st and 2nd down, win probability 20-80%, outside the last two minutes of each half, averaged from nflfastR's `pass_oe`.
- Repeatability: each 2022-25 team-season split into odd and even weeks; r between the halves, with a 95% interval from resampling team-seasons {rp['n_boot']:,} times. Split halves are half a season each, so a full-season stat repeats more than these r values suggest; the order between stats is the point.
- Recent form test: for every past season and cut week W from {ft['cuts'][0]} to {ft['cuts'][1]}, net EPA per play over weeks 1..W and over the four weeks ending at W, against the four weeks after W. The gap's interval resamples team-seasons.

## Limits

- Nothing here is adjusted for opponent, weather or game script, and a team's last four weeks can include its bye.
- Red-zone and third-down rates rest on 30 to 180 chances per team; most gaps in the middle of each list are within noise.
- The third-down model knows only yards to go; it does not know field position, score or the play call.
- Player rows are play-by-play credits: the passer on dropbacks, the rusher on runs, the targeted receiver on throws. Blocking and coverage are not in them.

## Reproduce

```bash
python -m projects.weekly_db --refresh   # re-downloads the season in progress
```

Code: [`projects/weekly_db.py`](../../projects/weekly_db.py). Numbers: [`findings.json`](findings.json).
"""


def weekly_section():
    if not (R / WDB / "findings.json").exists():
        return ""
    f = F(WDB)
    ft, r = f["form_test"], f["repeatability"]["r"]
    figs = ["what_repeats", "recent_form", "third_down_oe"]
    cells = "".join(f'<td width="33%"><a href="reports/{WDB}/"><img src="reports/{WDB}/{x}.png" width="100%"></a></td>' for x in figs)
    return (f"\n## 2026 weekly database\n\nEvery 2026 game as rows ({f['rows']['team_week']:,} team-games since 2022 and {f['rows']['player_week']:,} player-games this season), "
            f"rebuilt every week through Weeks {f['weeks'][0]}-{f['weeks'][1]}, with explosive plays, red-zone touchdown rate, third downs over expected and recent form. "
            f"First I test what repeats: offensive EPA per play splits at r = {r['off_epa'][0]:.2f} between halves of a season, red-zone touchdown rate at r = {r['rz_td_rate'][0]:.2f}, "
            f"and the season to date predicts the next four weeks better than the last four do (r = {ft['r_season_to_date']:.2f} vs {ft['r_last4']:.2f}). "
            f"[See the tables and leaderboards](reports/{WDB}/).\n\n<table><tr>{cells}</tr></table>\n")


DRAFT = "draft-2027-drew-mestemaker"
WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split()


def draft_section():
    """Link to the draft evaluation (built by projects/draft_mestemaker.py); numbers from its findings.json."""
    p = R / DRAFT / "findings.json"
    if not p.exists():
        return ""
    f = F(DRAFT)
    L, o = f["line"], f["opp"]
    me = o["cls"][0]
    band = next(b for b in f["base_rate"] if b["his_band"])
    return (f"\n## Draft board: 2027 quarterbacks\n\n[**Drew Mestemaker, QB, Oklahoma State: is he QB1?**](reports/{DRAFT}/) "
            f"NFL scouts have him first. Through {L['G']} games he has {L['Yards']:,} yards and {L['TD']} touchdowns, but against what his opponents allow he is "
            f"{me['over']:+.1f} rating points over expected, #{o['class_rank']} of {o['class_n']} in the class and below the first-round median ({o['fr_median']:+.1f}). "
            f"The evaluation uses {WORDS[L['G']]}-game comparisons with every first-round quarterback since 2021, an opponent adjustment, base rates "
            f"({band['round1']} of {band['n']} quarterbacks with a rating like his went in round 1) and a test of which numbers repeat.\n\n"
            f'<p align="center"><a href="reports/{DRAFT}/"><img src="reports/{DRAFT}/opponent_adjusted.png" width="720"></a></p>\n')


def _refreshed():
    """Date of the last data refresh in LOG.md (a new study is not a refresh); today if none is logged."""
    for l in reversed((ROOT / "LOG.md").read_text().splitlines()):
        if l.startswith("- 20") and l[14:].lower().startswith("weekly refresh"):   # the entry itself, not a study line that mentions one
            return date.fromisoformat(l[2:12])
    return date.today()


def top_readme():
    f2 = F("02-fourth-down-bot")
    g = f2["go_rate_clear_spots"]; ys = sorted(g)
    done = {s[:2] for s, _ in REPORTS}
    rows = []
    for slug, _ in REPORTS:
        m = META.get(slug, {})
        f = F(slug)
        t = m["tldr"](f)[m.get("headline", 0)] if m else ""
        rows.append(f"| {slug[:2]} | [**{m.get('short', slug)}**](reports/{slug}/) | {m.get('question', '')} | {t} | {', '.join(m.get('tags', []))} |")
    cells = []
    for slug, _ in REPORTS:
        m = META.get(slug, {})
        hero = m.get("hero", ("", ""))[0]
        cells.append(f'<td width="25%" valign="top"><a href="reports/{slug}/"><img src="reports/{slug}/{hero}" width="100%"></a><br><sub><b>{slug[:2]} {m.get("short", slug)}</b></sub></td>')
    gallery = "<table>\n" + "\n".join("<tr>" + "".join(cells[i:i + 4]) + "</tr>" for i in range(0, len(cells), 4)) + "\n</table>"
    up = [u for u in UPCOMING if u[0] not in done]
    upcoming = ("\n## Coming next\n\nNew studies are on the way; each follows the same [report standard](docs/report-standard.md).\n\n| # | Study | The question |\n|---|---|---|\n"
                + "\n".join(f"| {n} | {t} | {q} |" for n, t, q in up) + "\n") if up else ""
    log = [l for l in (ROOT / "LOG.md").read_text().splitlines() if l.startswith("- ")][-3:]
    badges = " ".join(_html_badge(b) for b in [
        badge("python", "3.10+", "1d2433"),
        badge("data", f"nflverse 2006-{ys[-1]}", "1d2433"), badge("studies", str(len(REPORTS)), "c2410c"),
        badge("refreshed", f"{_refreshed():%b %d %Y}", "6b7280"), badge("license", "all rights reserved", "6b7280")])
    ci = f'<a href="{REPO}/actions/workflows/tests.yml"><img src="{REPO}/actions/workflows/tests.yml/badge.svg" alt="tests"></a>'
    return f"""<p align="center"><img src="assets/banner.png" alt="NFL Analytics by Dylan Fanelli" width="100%"></p>

<p align="center">{ci} {badges}</p>

<p align="center"><b><a href="#the-studies">Studies</a> &nbsp;|&nbsp; <a href="#what-a-club-gets">What a club gets</a> &nbsp;|&nbsp; <a href="#how-i-work">How I work</a> &nbsp;|&nbsp; <a href="#under-the-hood">Under the hood</a> &nbsp;|&nbsp; <a href="docs/glossary.md">Glossary</a> &nbsp;|&nbsp; <a href="#about">About</a></b></p>

I'm Dylan Fanelli, and this is the NFL analytics portfolio I am building toward a job in a club front office. Each study starts from a question a coach, scout or general manager actually argues about, answers it with public data and a model I built, and ends with what a club would do with the answer. I test each model out of sample or with a bootstrap where the data allows and say so where it does not, I say what the data can't show, and the numbers on the study pages are written by code from each study's `findings.json`, not typed by hand.

**Headline work:** a [fourth-down decision bot](reports/02-fourth-down-bot/) on my own win-probability model, which comes close to nflfastR out of sample without beating it (Brier {f2['brier_ours']:.4f} vs {f2['brier_nflfastR_vegas_wp']:.4f} on {f2['wp_test_plays']:,} plays), and a [test of whether teams overpay for sacks](reports/07-box-score-tax/): a sack beyond what pressures predict adds about ${F('07-box-score-tax')['musd_per_lucky_sack_2026']:.2f}M a year to a contract, and against a pressure it is priced {F('07-box-score-tax')['tax_ratio']:.1f} times what it predicts (90% interval {F('07-box-score-tax')['tax_ratio_ci90'][0]:.1f} to {F('07-box-score-tax')['tax_ratio_ci90'][1]:.1f}).

<p align="center"><img src="assets/at-a-glance.png" alt="Selected studies at a glance" width="100%"></p>

<p><img src="assets/img/strip-helmets.jpg" width="100%" alt="All 32 NFL helmets on one wall"></p>

## The studies

| # | Study | The question | Headline | Methods |
|---|---|---|---|---|
{chr(10).join(rows)}

{gallery}
{snippets_section()}{weekly_section()}{draft_section()}{upcoming}
<a id="what-a-club-gets"></a>
## What a club gets

| Department | Question it answers | Study |
|---|---|---|
| Head coach and game management | Go, kick or punt on this fourth down? | [02 Fourth-Down Bot](reports/02-fourth-down-bot/) |
| Pro personnel and free agency | Are pass rushers, receivers and running backs priced for what repeats? Who to target in free agency? | [07 Box-Score Tax](reports/07-box-score-tax/), [08 YAC Tax](reports/08-yac-tax/), [09 Run Game Value](reports/09-run-game-value/) |
| Defensive staff | When is a sack worth the most? Are our takeaways a skill or a hot streak? | [03 Sack Leverage](reports/03-sack-leverage/), [11 Turnovers Forced](reports/11-turnovers-forced/) |
| Offensive staff | Should we pass more on early downs? | [06 Pass vs Run](reports/06-pass-run/) |
| Special teams | What is a kickoff worth under the new rule, and can returners or kickers be told apart yet? | [05 Kickoff Value](reports/05-kickoff-value/) |
| Front office and ownership | How much of our record will carry over, and how much was the bounces? | [04 Luck Index](reports/04-luck-index/) |
| Pro personnel and cap planning | What is a backup quarterback worth, and which teams are most exposed if the starter goes down? | [12 Backup QB Value](reports/12-backup-qb-value/) |
| Game prep | What does this crew call, and where does the road flag gap sit? | [01 Flag Audit](reports/01-flag-audit/) |
| College scouting and the draft room | In rounds 3-7, which positions return more than their slot, and on which measure? | [10 Draft Value](reports/10-draft-value/) |
| Every department | Which of this week's numbers can we trust, and how far should we regress the rest? | [13 Metric Stability Atlas](reports/13-metric-stability-atlas/) |

<a id="how-i-work"></a>
## How I work

Every study follows the same [report standard](docs/report-standard.md), modeled on how Big Data Bowl entries, Open Source Football articles and the nflverse model write-ups are built:

1. **A question first,** stated before the data, with prior public work credited.
2. **Stability before value.** A stat has to repeat before it can be called a skill or priced.
3. **Validation in the open:** out-of-sample tests, calibration, bootstraps, clustered standard errors and robustness tables.
4. **Results under headings that state the finding,** each with its figure.
5. **What a club does with it,** limitations and next steps on every page.
6. **Reproducible:** one command re-downloads the data and rebuilds the studies, charts and pages; `pytest` (run by GitHub Actions on every change, Python 3.10 and 3.12) tests the model and study logic on small made-up tables, checks that saved results are internally consistent, and checks that every page meets the standard. The tests do not prove a finding is right.

**Techniques used here:** gradient-boosted win probability with monotone constraints; decision analysis; expected points (EPA); empirical-Bayes shrinkage and Wilson intervals; split-half and year-to-year reliability with regression constants (Spearman-Brown); OLS with player-clustered standard errors; bootstrap resampling; Pythagorean expectation; contract valuation in cap-share terms; DuckDB SQL.

<a id="under-the-hood"></a>
## Under the hood

```mermaid
flowchart LR
    A[nflverse data<br>play-by-play, NGS, PFR,<br>Over The Cap, snaps] --> B[nflan library<br>loaders, WP model,<br>4th-down bot, stats]
    B --> C[projects/<br>one script per study]
    C --> D[reports/<br>findings.json, CSVs, charts]
    D --> E[scripts/build_readmes.py<br>scripts/build_figures.py]
    E --> F[README pages]
    B --> G[pytest<br>logic tests on made-up data,<br>consistency and page checks]
    D --> G
```

```
nflan/          library: data loading, win-probability model, 4th-down bot, penalty and stats helpers (unit-tested in tests/)
projects/       one script per study (python -m projects.<name>)
reports/        each study's write-up, figures, CSV outputs and findings.json
sql/            DuckDB queries answering the same questions straight from the parquet files
scripts/        update.py (weekly refresh), build_readmes.py, build_figures.py, report_meta.py
tests/          logic tests on made-up data, consistency checks on saved results, page-standard checks
docs/           report standard, glossary, data dictionary, inspiration notes
assets/         banner and at-a-glance figure
```

### Reproduce

```bash
pip install -r requirements.txt
python scripts/update.py          # downloads nflverse data (about 400 MB), runs every study, figures, tests and READMEs (the fourth-down bootstrap takes a while)
pytest -q
```

Each study also runs alone, for example `python -m projects.fourth_down_bot`.

## Data, glossary and credit

- Data: [nflverse](https://github.com/nflverse/nflverse-data) (CC-BY 4.0): play-by-play with nflfastR's EPA and win-probability models, officials, NFL Next Gen Stats, Pro Football Reference advanced stats, snap counts and Over The Cap contracts. See the [data dictionary](docs/data-dictionary.md).
- Terms used on these pages (EPA, WP, Brier score, PROE, clustered standard errors and more): [glossary](docs/glossary.md).
- Fourth-down method: the public idea behind [nfl4th](https://github.com/nflverse/nfl4th) by Ben Baldwin, rebuilt from scratch in Python.
- Inspiration: **Michael MacKelvie** (data storytelling) and **Brett Kollmann** (film plus numbers); each report links the video that started it. Notes in [`docs/inspiration.md`](docs/inspiration.md).
- All analysis, and any mistakes, are mine.

## Changelog

{chr(10).join(log)}

Full history: [LOG.md](LOG.md). Data refreshes weekly in season (last: {_refreshed():%B %d, %Y}, through the latest completed week of {ys[-1]}).

## License and citation

© 2026 Dylan Fanelli. All rights reserved. The code, reports and figures may be viewed here; they may not be copied, modified or used without written permission. See [LICENSE](LICENSE). To cite this work, use the **Cite this repository** button (from [CITATION.cff](CITATION.cff)).

<a id="about"></a>
## About

<table>
<tr>
<td width="32%" valign="top"><img src="assets/img/about-nfl.jpg" width="100%" alt="Dylan Fanelli at the NFL offices in New York City"><br><sub>At the NFL offices in New York City</sub></td>
<td valign="top">

Dylan Fanelli, M.S. Sport Management candidate at UMass Amherst (Mark H. McCormack Department). I am building this portfolio to show proficiency in NFL statistics and sabermetrics-style analysis.

I also keep a [baseball analytics portfolio](https://github.com/IForSureI/Dylan-Fanelli-Baseball-Analytics-Portfolio). [LinkedIn](https://www.linkedin.com/in/dylanfanelli/)

<sub>Photos are my own.</sub>

</td>
</tr>
</table>
"""

# ---------------------------------------------------------------------------------------------
# Presentation layer: every study README follows docs/report-standard.md
# ---------------------------------------------------------------------------------------------
import re  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_meta import META  # noqa: E402

REPO = "https://github.com/IForSureI/NFL-Analytics"
COLORS = {"status": "0b6e4f", "seasons": "1d2433", "method": "c2410c"}


def badge(label, msg, color):
    enc = lambda t: t.replace("-", "--").replace("_", "__").replace(" ", "%20").replace("/", "%2F").replace("+", "%2B")
    return f"![{label}: {msg}](https://img.shields.io/badge/{enc(label)}-{enc(msg)}-{color})"


def _split(body):
    """Split a study body into title, preamble lines, numbered findings, method/limits/files sections."""
    lines = body.strip("\n").split("\n")
    title = lines[0].lstrip("# ").strip()
    sec, cur = {"pre": []}, "pre"
    for ln in lines[1:]:
        m = re.match(r"^## (.+)$", ln)
        if m:
            cur = m.group(1).strip(); sec[cur] = []
        else:
            sec[cur].append(ln)
    found = "\n".join(sec.get("What I found", []))
    figs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", found)
    found = re.sub(r"^!\[[^\]]*\]\([^)]+\)\s*$", "", found, flags=re.M)
    items = re.findall(r"^(\d+)\. \*\*(.+?)\*\*\s*(.*)$", found, flags=re.M)
    method_key = next((k for k in sec if k not in ("pre", "What I found", "Limits", "Files")), None)
    return title, [l for l in sec["pre"] if l.strip()], items, figs, sec.get(method_key, []), method_key, sec.get("Limits", []), sec.get("Files", [])


def _fig(slug, file, cap):
    return f'<p align="center"><img src="{file}" width="720" alt="{cap}"></p>\n<p align="center"><sub>{cap}</sub></p>'


def wrap(slug, body, idx):
    m = META.get(slug)
    if m is None:
        return body
    f = F(slug)
    title, pre, items, figs, method, method_key, limits, files = _split(body)
    num, name_rest = title.split(" ", 1)
    name, sep, sub = name_rest.partition(": ")
    prev_s = REPORTS[idx - 1][0] if idx > 0 else None
    next_s = REPORTS[idx + 1][0] if idx + 1 < len(REPORTS) else None
    nav = [f"[← Portfolio](../../README.md)"]
    if prev_s:
        nav.append(f"[← {prev_s[:2]} {META.get(prev_s, {}).get('short', prev_s)}](../{prev_s}/)")
    if next_s:
        nav.append(f"[{next_s[:2]} {META.get(next_s, {}).get('short', next_s)} →](../{next_s}/)")
    navline = " &nbsp;|&nbsp; ".join(nav)
    out = [f"<sub>{navline}</sub>", "", f"# {num} {name}", f"### {sub[0].upper() + sub[1:]}" if sub else "", ""]
    out.append(" ".join([badge("status", "published", COLORS["status"]), badge("seasons", m["seasons"](f), COLORS["seasons"])]
                        + [badge("method", t, COLORS["method"]) for t in m["tags"]]))
    out += ["", "**TL;DR**", ""]  # a bold heading and a plain list, never a quote block (GitHub draws a side bar)
    for t in (m["tldr"](f) if "tldr" in m else [lead for _, lead, _ in items[:5]]):
        out.append(f"- {t}")
    out += ["", _fig(slug, *m["hero"]), ""]
    out += ["## Key numbers", "", "| Measure | Value |", "|---|---|"] + [f"| {a} | **{b}** |" for a, b in m["key"](f)] + [""]
    out += ["## Why it matters for a club", ""] + [f"- {w}" for w in m["why"]] + [""]
    out += ["## The question", "", f"**{m['question']}**", ""]
    for l in pre:
        if l.startswith("**The question:**"):
            t = l.replace("**The question:**", "").strip()
            t = t.split("? ", 1)[1] if t.lower().startswith("where is value hiding") else t
            out += [t[0].upper() + t[1:], ""]
    for l in pre:
        if not l.startswith(("**Data:**", "**Code:**", "**The question:**")):
            out.append(l + "  ")
    out += [""]
    data = next((l for l in pre if l.startswith("**Data:**")), None)
    if data:
        out += ["## Data", "", data.replace("**Data:**", "").strip(), ""]
    out += ["## Results", ""]
    placed = {m["hero"][0]}
    for n, lead, text in items:
        out += [f"### {n}. {lead}", "", text.strip(), ""]
        for tbl in (m["tables"](f).get(int(n), []) if "tables" in m else []):
            out += [tbl, ""]
        for file, cap in m["figs"].get(int(n), []):
            out += [_fig(slug, file, cap), ""]; placed.add(file)
    rest = [x for x in figs if x not in placed and all(x != q for v in m["figs"].values() for q, _ in v)]
    for x in rest:
        out += [_fig(slug, x, ""), ""]
    out += [f"## {'Method' if method_key in (None, 'Method') else method_key}", ""] + [l for l in method if l.strip()] + [""]
    if m.get("method_eq"):
        out += ["**In equations**", ""]
        for e in m["method_eq"]:
            out += ["- " + re.sub(r"\$([^$`]+)\$", lambda q: "$`" + q.group(1).strip() + "`$", e)]
        out += [""]
    out += ["## Validation", ""] + [f"- {v}" for v in m["validation"](f)] + [""]
    out += ["## Limitations", ""] + [l for l in limits if l.strip()] + [""]
    out += ["## Next steps", ""] + [f"- {x}" for x in m["next"]] + [""]
    code = next((l for l in pre if l.startswith("**Code:**")), "")
    mod = re.search(r"projects/(\w+)\.py", code)
    out += ["## Reproduce", "", "```bash", "pip install -r requirements.txt",
            f"python -m projects.{mod.group(1)}" if mod else "python scripts/update.py --no-download", "```",
            code.replace("**Code:**", "Code:").strip(), ""]
    out += ["## Files in this folder", "", "| File | What it holds |", "|---|---|"]
    ftxt = " ".join(files)
    listed = re.findall(r"`([^`]+)`", ftxt)
    descs = dict(m["files"])
    for k in descs:
        if k not in listed and (R / slug / k).exists():
            listed.append(k)
    for fn in listed:
        if fn == "findings.json":
            continue
        real = fn.replace("<season>", str(f.get("current_season", ""))) if "<" in fn else fn
        d = descs.get(real) or descs.get(fn) or next((v for k, v in descs.items() if k.split("_20")[0] == fn.split("_<")[0].split("_20")[0]), "")
        out.append(f"| [`{fn}`]({real if (R / slug / real).exists() else ''}) | {d} |".replace("[`" + fn + "`]()", "`" + fn + "`"))
    out.append("| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |")
    out += ["", "---", f"<sub>{navline}</sub>", "",
            f"<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *{name}*. NFL Analytics. {REPO}/tree/main/reports/{slug}</sub>", ""]
    return "\n".join(x for x in out if x is not None)


def money(md):
    """Escape currency dollar signs so GitHub does not read '$0.62M ... $3.92M' as inline math."""
    return re.sub(r"(?<!\\)\$(?=-?\d)", r"\\$", md)


def main():
    for i, (slug, fn) in enumerate(REPORTS):
        (R / slug / "README.md").write_text(money(wrap(slug, fn(), i)))
    if (R / SNIP / "findings.json").exists():
        (R / SNIP / "README.md").write_text(money(snippets()))
    if (R / WDB / "findings.json").exists():
        (R / WDB / "README.md").write_text(money(weekly_db()))
    (ROOT / "README.md").write_text(money(top_readme()))
    print("READMEs written")


if __name__ == "__main__":
    main()
