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
2. **Distance decides a sack's worth, and at the same distance third down usually costs more.** Expected points taken per sack ({f['sacks_in_table']:,} sacks): 3rd-and-1-2 {e['3&1-2']}, 3rd-and-3-6 {e['3&3-6']}, 3rd-and-7-10 {e['3&7-10']}, 3rd-and-11+ {e['3&11+']}; 2nd-and-1-2 {e['2&1-2']}, 2nd-and-3-6 {e['2&3-6']}, 2nd-and-7-10 {e['2&7-10']}, 2nd-and-11+ {e['2&11+']}. Third down minus second down at the same distance: {d['1-2'][0]:+.2f} at 1-2 yards (95% interval {d['1-2'][1]:+.2f} to {d['1-2'][2]:+.2f}), {d['3-6'][0]:+.2f} at 3-6 ({d['3-6'][1]:+.2f} to {d['3-6'][2]:+.2f}), {d['7-10'][0]:+.2f} at 7-10 ({d['7-10'][1]:+.2f} to {d['7-10'][2]:+.2f}), {d['11+'][0]:+.2f} at 11+ ({d['11+'][1]:+.2f} to {d['11+'][2]:+.2f}). The average third-down sack takes {f['epa_lost_3rd_down_sack_avg']:.2f} points and the average second-down sack {f['epa_lost_2nd_down_sack_avg']:.2f}. {_long_sack(d['11+'])}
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
- The in-season test splits at Week {f['split_week']}; with a {_games(f['current_games_range']).replace(' to ', '-')}-game sample, a team's takeaway rate is about {100 * f['current_reliability_to_rate']:.0f}% signal by the split-half test ({f['split_half']['to_rate']['split_half_r']:.2f} between odd and even weeks over a season).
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



def _long_sack(d):
    """Study 03's sentence on 3rd-and-11+, read from the interval of third down minus second down there."""
    if d[1] <= 0 <= d[2]:
        return "The one place a second-down sack matches a third-down sack is third-and-long, where the offense was unlikely to convert anyway."
    if d[2] < 0:
        return f"Third-and-long is the one place the order flips: there a second-down sack takes {-d[0]:.2f} more than a third-down sack, because the offense was unlikely to convert the third down anyway."
    return "Third-and-long is where the gap is smallest, because the offense was unlikely to convert anyway."


def _games(r):
    """'13' when every team has played the same number of games, '12 to 13' otherwise."""
    return f"{r[0]}" if r[0] == r[1] else f"{r[0]} to {r[1]}"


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
    iol = f"{r1['IOL']['av_surplus']:+.1f} AV, interval {r1['IOL']['av_ci'][0]:+.2f} to {r1['IOL']['av_ci'][1]:+.1f}"
    r1_beat = (f"First-round {_j(r1_av_beat)} beat their slot in AV" + (f" ({iol}), so not every non-premium position is a bad first-round bet." if "IOL" in r1_av_beat else ".")
               if r1_av_beat else "No first-round position clearly beats its slot in AV.")
    if "IOL" not in r1_av_beat:
        r1_beat += f" Interior linemen come closest among the non-premium positions ({iol}), and that interval now reaches zero."
    return f"""# 10 Draft Value: {draft_verdict(f)}

**The question:** if the draft prices positions correctly, a pick at any position should return about what the average pick at the same slot returns. A position whose late-round picks beat their slot on more than one measure is being taken too late; one that falls short is being taken too early. My hypothesis going in was that the AV results would hold up in the money test. They did not: career AV and second-contract money rank the positions very differently, and only one money gap is clear.
**Inspired by:** Michael MacKelvie, [The Safest Pick is the Most Dangerous in the NFL]({YT}H8rolEibsPg) and [NFL Teams Know How To Draft - Why Don't They?]({YT}2Kdb2b0em-I).
**Data:** nflverse `draft_picks` (Pro Football Reference draft tables) for the {f['draft_classes']} drafts: {f['picks_all']:,} picks, {f['picks']:,} after dropping {f['specialists_dropped']} kickers, punters and long snappers and {f['unresolved_dropped']} picks whose generic position (DB, LB) could not be split; {f['picks_r37']:,} of them in rounds 3-7. Over The Cap contracts via nflverse for second contracts ({f['contract_classes']} classes, {f['picks_contract']:,} picks: Over The Cap lists every drafted player from 2011 on). nflverse snap counts for rookie-deal playing time ({f['snap_classes']} classes, {f['picks_snaps']:,} picks). The 2021 class is the cutoff: it has played five seasons, so careers are mostly observed; career AV is scaled to the class average so short careers are not punished for being short.
**Code:** [`projects/draft_value.py`](../../projects/draft_value.py)

## What I found
1. **The value of a pick falls steeply through round 1, then flattens.** On the smoothed curve, the top five picks expect {f['av_top5']:.0f} career AV on average, pick 32 {av['32']:.0f}, pick 100 {av['100']:.0f} and pick 200 {av['200']:.0f}: pick 32 keeps {100 * f['av_share_of_top5']['32']:.0f}% of a top-five pick's value, pick 100 {100 * f['av_share_of_top5']['100']:.0f}%. (Pick 1 alone, {av['1']:.0f}, rests on 16 players, so I anchor on the top five.) Round 1 alone loses {f['av_drop_r1']:.0f} AV; picks 64 to 250 together lose {f['av_drop_r3_7']:.0f}. In second-contract money the curve runs from {ap['10']:.1f}% of the cap a year at pick 10 to {ap['100']:.1f}% at pick 100 and {ap['250']:.2f}% at pick 250. The chance of becoming a starter falls from {100 * st['100']:.0f}% at pick 100 to {100 * st['250']:.0f}% at pick 250, and of earning a second contract worth 1%+ of the cap from {100 * sc['100']:.0f}% to {100 * sc['250']:.0f}%. Fit on all classes but one and scored on the class left out, the curve beats plain round averages for every outcome (career AV {cv['w_av_adj']['improvement_pct']:.1f}% lower squared error, money {cv['apy_pct']['improvement_pct']:.1f}%); most of the spread between players is not explained by the slot at all.
2. **In career AV, late-round linemen beat their slot; quarterbacks, tight ends, corners and receivers fall short.** Rounds 3-7, career AV against the curve at the same picks: {'; '.join(avs(p) for p in beat)}. Below: {'; '.join(avs(p) for p in short)}. {len(f['r37_av_clear'])} of 11 intervals clear zero, {len(f['r37_av_holm_clear'])} after correcting for testing 11 positions (Holm){'; ' + _j([p for p in f['r37_av_clear'] if p not in f['r37_av_holm_clear']]) + (' do' if len(set(f['r37_av_clear']) - set(f['r37_av_holm_clear'])) > 1 else ' does') + ' not survive the correction' if set(f['r37_av_clear']) - set(f['r37_av_holm_clear']) else ''}. In picks, OT output sits about {r['OT']['picks_earlier']:.0f} picks earlier than where they were taken (95% interval {r['OT']['picks_earlier_ci'][0]:.0f} to {r['OT']['picks_earlier_ci'][1]:.0f}), IOL {r['IOL']['picks_earlier']:.0f} and IDL {r['IDL']['picks_earlier']:.0f}. In the round-by-round table, {f['grid_cells_r37_clear']} of {f['grid_cells_r37']} position-round cells in rounds 3-7 clear zero, where about {0.05 * f['grid_cells_r37']:.0f} would by chance.
3. **Second-contract money does not confirm the AV ranking, mostly because of quarterbacks and tight ends.** The money a player earned on his second deal, as a share of the cap, is the market's own price for him, so it measures position value the way teams pay for it. On it, only {_j(f['r37_apy_clear'])} clear{'s' if len(f['r37_apy_clear']) == 1 else ''} zero in rounds 3-7: {'; '.join(money(p) for p in f['r37_apy_clear'])}. Across the 11 positions the AV rank and the money rank correlate at {f['r37_rank_corr_av_apy']:.2f}, {f['r37_rank_corr_av_apy_no_qb']:.2f} without quarterbacks and {f['r37_rank_corr_av_apy_no_qb_te']:.2f} without quarterbacks and tight ends (11 points, so these are rough). Late-round quarterbacks are {_sgn(r['QB']['av_rel'], 0, True)} in AV but {_sgn(r['QB']['apy_rel'], 0, True)} in money (backups get paid; interval {r['QB']['apy_ci'][0]:+.2f} to {r['QB']['apy_ci'][1]:+.2f}), and tight ends are {_sgn(r['TE']['av_rel'], 0, True)} in AV while becoming starters {100 * r['TE']['start_over']:+.0f} points more often than their slot. Among the other positions the two measures mostly agree in direction, but only running backs are clear in money. AV gives linemen credit through games started and team offense, so part of the linemen's AV edge may be how AV is built.
4. **The three clearest inefficiencies, by a rule set before the results, hold in AV and only point the same way in contract money.** The rule: rounds 3-7 pooled, the AV interval clear of zero, second-contract APY with the same sign, ranked by the weaker of the two z-scores. {f['inefficiency_rule_n']} positions pass ({_j(x['pos'] for x in f['rule_passers'])}); the three strongest are below, and none of them clears zero in APY on its own. (1) {ineff(ine[0]) if len(ine) > 0 else ''} (2) {ineff(ine[1]) if len(ine) > 1 else ''} (3) {ineff(ine[2]) if len(ine) > 2 else ''} IDL's second-contract rate does clear zero, but its rookie-deal snap measure is below the slot: interior linemen rotate, so fewer of their games reach half the snaps, and on that measure the case for IDL is weaker. The list is fragile: {'; '.join(f"{k}: {_j(p for p, _ in v)}" for k, v in f['rule_versions'].items() if k != 'main')}. {_j(_always(f)) or 'No position'} {'is' if len(_always(f)) == 1 else 'are'} in the top three in all {len(f['rule_versions'])} versions. The late-round hits behind the "too late" groups include {exs}. Running backs miss the rule only because their AV interval reaches {rb['av_ci'][1]:+.2f} AV ({_ci_pct(rb['av_rel_ci'])} against the slot), a borderline miss; they are one of {sum(v == f['robust_n'] for v in f['robust_sign_agree'].values())} positions ({_j([p for p, v in f['robust_sign_agree'].items() if v == f['robust_n']])}) on the same side of the slot in all {f['robust_n']} versions of the test, and the only position clear in money under both the pick and the class bootstrap: {money('RB')}, and {pp(rb, 'start_over')} on becoming a starter.
5. **Risk and return: no late-round position is a safe bet.** MacKelvie's Sharpe ratio (mean surplus over its spread, rounds 3-7) is highest for {_j(sh[:3])} ({', '.join(f"{r[p]['sharpe']:+.2f}" for p in sh[:3])}) and lowest for {_j(sh[-2:])} ({', '.join(f"{r[p]['sharpe']:+.2f}" for p in sh[-2:])}). Even the best is small: a late-round pick's career AV spreads {f['r37_av_sd_all']:.1f} around the curve, and only {100 * f['share_beat_slot_all']:.0f}% of all late-round picks beat their slot (the average is pulled up by a few stars). The best positions raise that to {100 * min(v for v in f['share_beat_slot'].values() if v >= max(f['share_beat_slot'].values()) - 0.01):.0f}-{100 * max(f['share_beat_slot'].values()):.0f}% ({_j([p for p, v in f['share_beat_slot'].items() if v >= max(f['share_beat_slot'].values()) - 0.01])}); late-round quarterbacks beat it {100 * f['share_beat_slot']['QB']:.0f}% of the time.
6. **MacKelvie's "safe pick" claim partly holds in round 1.** He argues that "safe" first-round picks at non-premium positions (TE, S, LB, IOL, RB) are the riskiest for what they return. First-round picks at {_j(r1_money_short)} returned less second-contract money than their slot (RB {r1['RB']['apy_surplus']:+.2f}, LB {r1['LB']['apy_surplus']:+.2f}, S {r1['S']['apy_surplus']:+.2f} points of cap a year; each interval below zero), and first-round {_j(r1_av_short)} fell short in AV. {r1_beat} Round-1 cells hold {min(x['n'] for x in r1.values())} to {max(x['n'] for x in r1.values())} picks each, so these intervals are wide.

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
9. **{f['current_season']} through Week {f['through_week']}: regress offense EPA about {100 * cr['off_epa']:.0f}%, defense EPA about {100 * cr['def_epa']:.0f}%.** With {_games(f['current_games_range'])} games played, the median team's net EPA per play should be pulled {100 * cr['net_epa']:.0f}% of the way to the league mean and its point differential {100 * cr['res_point_diff']:.0f}%. Regressing does not reorder teams on one number (every team has about the same sample), but it does change how far apart they are. Point differential and regressed net EPA put {f['current_point_diff_vs_net_epa_rank_moves_3plus']} of {f['current_table_teams']} teams three or more places apart, and finding 5 says the two forecast the rest of the season about equally, so for those teams the honest answer is in between. `teams_{f['current_season']}_regressed.csv` has every team.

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


def _ex_verdict(f):
    """The title and the bet follow the result: does the rate repeat less than the other plays, and does it help a forecast."""
    rp = f["repeat"]; pr = f["predict"]
    luck = rp["off_expl_minus_non_yoy"][2] < 0 and rp["def_expl_minus_non_yoy"][2] < 0
    helps = [s for s in ("off", "def", "net") if pr[s]["add_expl_to_epa"]["delta"][1] > 0]
    share = f["value"]["net_epa_share_expl"][0]
    skill = "mostly luck" if luck else ("partly a skill" if min(rp["off_resid_yoy"][1], rp["def_resid_yoy"][1]) > 0 else "a skill I cannot separate from efficiency")
    fc = "no help forecasting next season" if not helps else "a help forecasting next season"
    title = f"{100 * share:.0f}% of the gap between teams, {skill}, and {fc}"
    if luck and not helps:
        bet = "Both halves held."
    elif not luck and not helps:
        bet = "The forecasting half held; the luck half did not."
    elif luck and helps:
        bet = "The luck half held; the forecasting half did not."
    else:
        bet = "Neither half held."
    return title, bet, helps

def _r2txt(r2, what):
    return f"{what} explains {100 * r2:.1f}%" if r2 >= 0.005 else f"{what} explains none of it (R² {r2:.3f})"

def explosive_plays():
    from report_meta import _kg, _kgci
    f = F("14-explosive-plays")
    st = f["stability"]; rp = f["repeat"]; v = f["value"]; pr = f["predict"]; w = f["within"]; rob = f["robustness_defs"]
    title, bet, helps = _ex_verdict(f)
    def r3(x):
        return f"{x[0]:.2f} ({x[1]:.2f} to {x[2]:.2f})"
    def yy(m):
        r = st[m]
        return f"{r['yoy_r']:.2f} ({r['yoy_ci'][0]:.2f} to {r['yoy_ci'][1]:.2f})"
    def sh(m):
        r = st[m]
        return f"{r['split_half_r']:.2f} ({r['split_half_ci'][0]:.2f} to {r['split_half_ci'][1]:.2f})"
    def kg(m):
        return f"{_kg(st[m])} games ({_kgci(st[m])})"
    def dlt(d):
        p, lo, hi = d["delta"]
        return f"{p:+.3f} (95% interval {lo:+.3f} to {hi:+.3f})".replace("-0.000", "0.000")
    od, dd = rp["off_expl_minus_non_yoy"], rp["def_expl_minus_non_yoy"]
    off_lead = ("On offense, explosive rate repeats less than efficiency on the other plays." if od[2] < 0 else
                "On offense, explosive rate repeats more than efficiency on the other plays." if od[1] > 0 else
                "On offense, explosive rate repeats, but less than efficiency on the other plays, and the gap is not clear of zero.")
    def_lead = ("On defense, explosive plays allowed repeat less than efficiency on the other plays." if dd[2] < 0 else
                "On defense, explosive plays allowed repeat more than efficiency on the other plays." if dd[1] > 0 else
                "On defense, explosive plays allowed repeat about as well as the other plays" + ("; explosive passes allowed are close to noise within a season." if st["def_expl_pass_rate"]["split_half_r"] < 0.2 else "."))
    pts = v["points_per_net_explosive"]; pn = v["points_per_010_non_epa"]
    sd_ex = v["sd_net_expl_pg"] * pts[0]; sd_non = v["sd_net_non_epa"] * pn[0] * 10
    o, d_, n = pr["off"], pr["def"], pr["net"]
    top = "; ".join(f"{t} {raw:.1f}% (regressed {reg:.1f}%)" for t, raw, reg in f["current_top_off_expl"])
    s13 = f.get("study13", {})
    s13_txt = (f" Study 13, on {s13['off_explosive']['seasons']} with its own play filter, found offense explosive rate at split-half r = {s13['off_explosive']['split_half_r']:.2f} and year-to-year {s13['off_explosive']['yoy_r']:.2f}, and defense at {s13['def_explosive']['split_half_r']:.2f} and {s13['def_explosive']['yoy_r']:.2f}, the same picture over twenty seasons."
               if "off_explosive" in s13 else "")
    return f"""# 14 Explosive Plays: {title}

**The question:** coaches call explosive plays the thing that decides games, and analysts often call them noise. I asked three questions before looking at the results. Is a team's explosive-play rate, on offense and allowed on defense, as repeatable as its EPA per play on the other plays? How much of a team's net EPA and point differential comes from explosive plays? And does explosive rate predict next season's EPA per play beyond EPA itself, out of sample? My bet going in: explosive plays carry a large share of the margin, but the rate is mostly luck, so it repeats less than the other plays and adds nothing to a forecast once EPA is known. {bet}
**Inspired by:** the explosive-play view in my [2026 weekly database](../2026-weekly-database/), and the offense-versus-defense stability question in [study 13](../13-metric-stability-atlas/).
**Data:** nflverse play-by-play, regular seasons {f['seasons']} ({f['plays']:,} runs and dropbacks, {f['explosive_plays']:,} of them explosive, {f['games']:,} games, {f['team_seasons']} team-seasons; nflfastR EPA), plus {f['current_season']} through Week {f['through_week']} for the current-season table only (pulled {f['pulled'].get(f"pbp_{f['current_season']}.parquet", '')}), via [nflverse](https://github.com/nflverse/nflverse-data). An explosive play is {f['definition']['text']}.
**Code:** [`projects/explosive_plays.py`](../../projects/explosive_plays.py)

## What I found
1. **Explosive plays are {100 * v['share_plays_explosive']:.0f}% of plays and carry {100 * v['net_epa_share_expl'][0]:.0f}% of the differences in net EPA per play between teams.** An explosive play averages {v['epa_per_explosive']:+.2f} EPA and every other play {v['epa_per_non_explosive']:+.3f}; explosive plays hold {100 * v['share_positive_epa_from_explosive']:.0f}% of all positive EPA, and a team averages {v['explosive_per_team_game']:.1f} of them a game. Splitting each team-season's EPA per play into the part from explosive plays and the part from the rest (seasons centred), the explosive part carries {100 * v['off_epa_share_expl'][0]:.0f}% of the variance of offense EPA per play (95% interval {100 * v['off_epa_share_expl'][1]:.0f}% to {100 * v['off_epa_share_expl'][2]:.0f}%), {100 * v['def_epa_share_expl'][0]:.0f}% of defense EPA per play allowed ({100 * v['def_epa_share_expl'][1]:.0f}% to {100 * v['def_epa_share_expl'][2]:.0f}%) and {100 * v['net_epa_share_expl'][0]:.0f}% of net EPA per play ({100 * v['net_epa_share_expl'][1]:.0f}% to {100 * v['net_epa_share_expl'][2]:.0f}%). The two parts move together (r = {v['corr_expl_comp_non_comp']:.2f}): teams that win the other plays also tend to win the big ones.
2. **One more explosive play per game than the opponent is worth about {pts[0]:.1f} points of margin per game.** Holding EPA per play on the other plays fixed, each net explosive play per game goes with {pts[0]:.2f} points of point differential per game (95% interval {pts[1]:.2f} to {pts[2]:.2f}); +0.10 of net EPA per play on the other plays goes with {pn[0]:.1f} ({pn[1]:.1f} to {pn[2]:.1f}). Teams spread {v['sd_net_expl_pg']:.2f} net explosive plays a game apart (one standard deviation, about {sd_ex:.1f} points) and {v['sd_net_non_epa']:.3f} EPA per play apart on the other plays (about {sd_non:.1f} points). Of the point differential the two parts explain (R² = {v['margin_r2'][0]:.2f}), explosive plays carry {100 * v['margin_share_of_explained_expl']:.0f}% (Pratt split: {v['margin_pratt_expl'][0]:.2f} of {v['margin_r2'][0]:.2f}, 95% interval {v['margin_pratt_expl'][1]:.2f} to {v['margin_pratt_expl'][2]:.2f}).
3. **{off_lead}** Offense explosive rate has split-half r = {sh('off_expl_rate')} and is half signal after {kg('off_expl_rate')}; EPA per play on the other plays has {sh('off_non_epa')}, half signal after {kg('off_non_epa')}. Season to season, explosive rate repeats at r = {yy('off_expl_rate')} and the other plays at {yy('off_non_epa')}; on the same {rp['pairs']} pairs the gap is {od[0]:+.2f} (95% interval {od[1]:+.2f} to {od[2]:+.2f}). Explosive dropbacks repeat at {yy('off_expl_pass_rate')} and explosive runs at {yy('off_expl_run_rate')}.{s13_txt}
4. **{def_lead}** Defense explosive rate allowed has split-half r = {sh('def_expl_rate')} and repeats season to season at {yy('def_expl_rate')}; EPA per play allowed on the other plays has {sh('def_non_epa')} and {yy('def_non_epa')}, a gap of {dd[0]:+.2f} ({dd[1]:+.2f} to {dd[2]:+.2f}). Within a season, explosive passes allowed are half signal only after {kg('def_expl_pass_rate')}; explosive runs allowed after {kg('def_expl_run_rate')}, and they repeat into the next season at {yy('def_expl_run_rate')}.
5. **The part of explosiveness that efficiency does not explain still repeats, but the size of each explosive play does not.** Explosive rate and EPA per play on the other plays are related (r = {rp['off_expl_vs_non_r']:.2f} on offense, {rp['def_expl_vs_non_r']:.2f} on defense). The part of explosive rate left after taking out what the other plays predict repeats season to season at r = {r3(rp['off_resid_yoy'])} on offense and {r3(rp['def_resid_yoy'])} on defense, so big-play ability is partly its own trait, not only a sign of a good offense. EPA per explosive play (how big the big plays are) has split-half r = {sh('off_epa_per_expl')} on offense and {sh('def_epa_per_expl')} on defense: close to noise.
6. **Out of sample, explosive rate adds {"nothing" if not helps else "something"} to next season's EPA per play.** Fit on season pairs inside {f['train']} and tested on outcomes in {f['test']} ({o['n_test']} team-seasons), this season's EPA per play explains {100 * o['r2_epa']:.1f}% of next season's offense EPA per play; adding explosive rate changes that by {dlt(o['add_expl_to_epa'])}. For defense, {_r2txt(d_['r2_epa'], 'EPA per play allowed')} and explosive rate adds {dlt(d_['add_expl_to_epa'])}; for net EPA per play, {100 * n['r2_epa']:.1f}% and {dlt(n['add_expl_to_epa'])}. Replacing EPA with its two parts (EPA on the other plays plus explosive rate) changes offense R² by {dlt(o['split_vs_epa'])}. Within a season, the first {f['early_games']} games' explosive rate adds {dlt(w['off']['add_expl_to_epa'])} to the first {f['early_games']} games' EPA per play at predicting offense EPA per play over games {f['early_games'] + 1} on. In the training seasons, explosive rate's coefficient next to EPA per play is {o['train_coef_expl']:+.2f} (95% interval {o['train_coef_expl_ci'][0]:+.2f} to {o['train_coef_expl_ci'][1]:+.2f}).
7. **{f['current_season']} through Week {f['through_week']}: the explosive-rate leaders are {", ".join(t for t, _, _ in f['current_top_off_expl'])}, and {100 * f['current_share_signal_expl']['off']:.0f}% of a typical offense's gap from average is signal so far.** The league rate is {f['current_league_expl_rate']:.2f}% of plays. The top three offenses by regressed explosive rate: {top}. For the median team, {100 * f['current_share_signal_expl']['off']:.0f}% of its distance from average in offense explosive rate is signal so far ({100 * f['current_share_signal_non']['off']:.0f}% for EPA per play on the other plays), and {100 * f['current_share_signal_expl']['def']:.0f}% on defense. `teams_{f['current_season']}.csv` has every team, raw and regressed.

![Value share](value_share.png)
![Repeatability](repeatability.png)
![Out of sample](out_of_sample.png)
![Offenses](offenses_{f['current_season']}.png)

## Method
- **Plays and the definition.** Regular-season runs and dropbacks with an EPA and a down, two-point tries left out. A dropback is nflfastR's `qb_dropback` (passes, sacks and scrambles); everything else is a designed run. An explosive play is {f['definition']['text']}, the cut-offs used in the weekly database. Yards are `yards_gained`, so a sack is never explosive and a 20-yard scramble is. Teams are franchises (OAK to LV). EPA is nflfastR's expected points added.
- **Repeatability.** Split-half: each team-season's games are shuffled into two halves {f['n_splits']} times and the halves correlated across teams with each season's league mean taken out; the regression constant k (the plays at which a number is half signal) comes from r = n / (n + k), turned into games with the median plays per game. Year to year: a full season against the same franchise's next season, seasons centred. The engine is the one built for [study 13](../13-metric-stability-atlas/). EPA on non-explosive plays is total EPA on those plays over their count.
- **Value.** EPA per play = (EPA on explosive plays + EPA on the other plays) / all plays, so the two parts add up exactly. The share of the variance across team-seasons each part carries is cov(part, total) / var(total), which sums to one. Point differential per game is regressed on the two net parts (Pratt's split of R², which sums to R²), and on net explosive plays per game and net EPA per play on the other plays for the points per explosive play.
- **Prediction.** Each team-season's numbers (seasons centred) against the same franchise's EPA per play the next season. Training pairs have both seasons inside {f['train']}; test pairs have the outcome season in {f['test']}. The gain is the change in out-of-sample R² (scored against the training mean) from adding explosive rate to EPA per play. A within-season version uses games 1-{f['early_games']} against games {f['early_games'] + 1} on, same split of seasons.
- **Intervals.** Every interval resamples whole franchises ({f['boot']:,} draws), so a team's seasons are not treated as independent. For the out-of-sample gain, each draw resamples the training teams and the test teams and refits both models.

## Limits
- Explosive plays are defined by yards, not by EPA. A 10-yard run on 3rd-and-15 counts and a 9-yard touchdown run does not. Four other cut-offs are tested under Validation and in `robustness_definitions.csv`.
- Penalties on a play are in its EPA but not in its yards, so a long pass wiped out by a penalty is not explosive, and a defensive pass interference flag that gains 40 yards is not either.
- Eight seasons give {f['team_seasons']} team-seasons and {o['n_test']} test pairs, so the out-of-sample intervals are wide; the forecast test can rule out a large gain, not a small one.
- Year-to-year r mixes the trait with roster, coaching and quarterback changes. The study does not follow players, so it cannot say whether big-play ability belongs to the receiver, the quarterback, the play-caller or the line.
- Opponents are not adjusted for. Part of a defense's explosive plays allowed is who it played.
- The {f['current_season']} table regresses each team toward the league by the k above; it does not use last season, so it is a read of this season only.

## Files
`repeatability.csv`, `team_seasons.csv`, `prediction.csv`, `robustness_definitions.csv`, `teams_<season>.csv`, `findings.json`
"""

def _tdl_prior(f):
    """My prior (both mostly luck), stated against the result whichever way it falls."""
    t, r = f["prior_held_third"], f["prior_held_rz"]
    if t and r:
        return "my prior that both are mostly luck held"
    if not t and not r:
        return "my prior that both are mostly luck failed"
    return ("my prior that both are mostly luck held for the red zone and failed for third downs" if r else
            "my prior that both are mostly luck held for third downs and failed for the red zone")

def _tdl_team(r):
    return (f"**{r['team']}** ({r['games']} games): {r['pts_pg_obs']:+.1f} points a game against expected so far "
            f"(95% interval {r['pts_pg_obs_ci'][0]:+.1f} to {r['pts_pg_obs_ci'][1]:+.1f}); third downs {r['third_conv']} of {r['third_att']} "
            f"({100 * r['third_rate']:.0f}% against {100 * r['third_expected']:.0f}% expected), red zone {r['rz_td']} touchdowns on {r['rz_trips']} trips "
            f"({100 * r['rz_rate']:.0f}% against {100 * r['rz_expected']:.0f}%). Regressed, {r['pts_pg_reg']:+.1f} a game "
            f"({r['pts_pg_reg_ci'][0]:+.1f} to {r['pts_pg_reg_ci'][1]:+.1f}), so expect about {abs(r['fallback_pts_pg']):.1f} points a game "
            f"{'less' if r['fallback_pts_pg'] > 0 else 'more'} from these two phases, about {abs(r['fallback_wins_rest']):.2f} wins over the last {r['games_left']} games")

def third_down_luck():
    f = F("15-third-down-luck")
    s = f["stability"]; tm = f["third_model"]; rm = f["rz_model"]; eb = f["eb_forecast"]; pr = f["predict"]; cu = f["current"]
    t3, rz = s["third_oe"], s["rz_oe"]
    def sh(m):
        return f"{s[m]['split_half_r']:.2f} ({s[m]['split_half_ci'][0]:.2f} to {s[m]['split_half_ci'][1]:.2f})"
    def yy(m):
        return f"{s[m]['yoy_r']:.2f} ({s[m]['yoy_ci'][0]:.2f} to {s[m]['yoy_ci'][1]:.2f})"
    def kg(m):
        hi = s[m]["k_games_ci"][1]
        return f"{s[m]['k_games']:.0f} games ({s[m]['k_games_ci'][0]:.0f} to {'no upper bound' if hi is None else f'{hi:.0f}'})"
    def c(v, d=3):
        return f"{v[0]:+.{d}f} ({v[1]:+.{d}f} to {v[2]:+.{d}f})"
    cb = pr["third_next_vs_offense"]["coef"]; ce = pr["epa2"]["coef"]; cw = pr["win2"]["coef"]
    gap = tm["brier_full_minus_ytg"]
    fb = cu["fall_back"]; up = cu["bounce_up"]
    names = [r["team"] for r in fb]
    nm = " and ".join(names) if len(names) <= 2 else ", ".join(names[:-1]) + " and " + names[-1]
    wlead = ("A first-half third-down edge does not cost second-half wins; with point differential held fixed, it is followed by more of them." if f["first_half_third_adds_wins"] else
             "A first-half third-down or red-zone edge is followed by fewer second-half wins than point differential predicts." if f["first_half_edge_costs_wins"] else
             "A first-half third-down or red-zone edge tells me nothing about second-half wins once point differential is known.")
    up_txt = ("" if not up else " At the other end, " + "; ".join(_tdl_team(r) for r in up) + ".")
    no_reg = ("No team's regressed third-down rate has a 95% interval clear of zero" if not cu["third_reg_ci_above_zero"] else
              f"Only {', '.join(cu['third_reg_ci_above_zero'])} keep a regressed third-down interval clear of zero")
    return f"""# 15 Third Downs and the Red Zone: third downs over expected are {f['third_label']}, red-zone TD rate is {f['rz_label']}

**The question:** A team that converts more third downs, or scores touchdowns on more of its red-zone trips, than its situations predict looks efficient. Is that a trait it keeps, or a run of bounces that fades? Before looking, I expected both to be mostly luck: to repeat weakly, to regress hard, and to fade in the second half of a season. My 2026 weekly database found third downs over expected repeat weakly between halves of a season (2022-25) and red-zone TD rate barely; here I rebuild both from scratch on {f['team_seasons']} team-seasons with better expectations. The result: {_tdl_prior(f)}.
**Inspired by:** Brett Kollmann, [Not all sacks are created equal.]({YT}o6q1dd0mI8Q), and Michael MacKelvie, [We Measured "Luck" in the NFL. It's a BIG deal.]({YT}Zfin10hS0YM). Study 13 in this portfolio flagged red-zone TD rate allowed as close to noise; this study asks the same of the offense and of third downs.
**Data:** nflverse play-by-play, regular seasons {f['seasons']} ({f['third_downs_all']:,} third downs, {rm['trips_all']:,} red-zone trips, {f['team_games']:,} team-games) and {f['current_season']} through Week {f['through_week']}, with nflfastR EPA and drive fields, via [nflverse](https://github.com/nflverse/nflverse-data), pulled {f['pulled'].get(f"pbp_{f['current_season']}.parquet", '')}. The {f['current_season']} season is left out of every estimate and used only for the current-season table.
**Code:** [`projects/third_down_luck.py`](../../projects/third_down_luck.py)

## What I found
1. **The third-down expectation is calibrated out of sample, and the extra context beats yards to go alone by a little.** Fit on {f['model_train']} ({tm['train_n']:,} third downs) and scored on {tm['test_n']:,} in {f['model_test']}, the full model (yards to go, field position, score, quarter, the clock and the offense's early-down pass rate so far that season) has a Brier score of {tm['brier_full']:.4f}, against {tm['brier_ytg']:.4f} for yards to go alone and {tm['brier_const']:.4f} for the league rate (skill {100 * tm['brier_skill_vs_const']:.1f}% over the league rate). The gain over yards to go alone is {gap[0]:+.5f} (95% interval {gap[1]:+.5f} to {gap[2]:+.5f}, resampling games): real but small, because distance carries most of the information. Calibration slope {tm['cal_slope']:.2f} (1 is perfect); no decile is off by more than {100 * tm['cal_max_abs_gap']:.1f} points. In a neutral spot the model gives 3rd-and-1 {100 * tm['expected_neutral_by_ytg']['1']:.0f}%, 3rd-and-5 {100 * tm['expected_neutral_by_ytg']['5']:.0f}% and 3rd-and-10 {100 * tm['expected_neutral_by_ytg']['10']:.0f}%.
2. **Red-zone touchdown chances fall from {100 * rm['expected_at']['1']:.0f}% at the 1 to {100 * rm['expected_at']['20']:.0f}% at the 20, and a touchdown is worth about {f['value_rz_td_points']:.1f} points over the other ways a trip ends.** The start-yard-line model beats the league rate out of sample by a Brier skill of {rm['brier_skill_vs_const']:.3f} ({rm['test_n']:,} trips in {f['model_test']}); its largest calibration gap in five bins is {100 * rm['cal_max_abs_gap']:.1f} points. A touchdown trip yields {f['rz_points_td_trip']:.2f} points and any other trip {f['rz_points_other_trip']:.2f}. A third-down conversion is worth {f['value_conversion_epa']:.2f} expected points over a failure. These two prices turn each team's rates into points per game.
3. **Third downs over expected are {f['third_label']} after a full season.** Split into random halves of each season, a team's third downs over expected correlate at r = {sh('third_oe')}; odd vs even weeks give {t3['odd_even_r']:.2f}. On 2022-25 alone, odd vs even weeks give {t3['odd_even_2022_r']:.2f} ({t3['odd_even_2022_ci'][0]:.2f} to {t3['odd_even_2022_ci'][1]:.2f}, {t3['seasons_2022']} team-seasons), which reproduces the weekly database's number. Season to season it repeats at {yy('third_oe')}. That makes it half signal after {kg('third_oe')} of typical volume ({t3['k']:.0f} attempts), so a full 17-game season is {100 * t3['rel_17']:.0f}% signal. The spread of true team levels is about {100 * t3['tau']:.1f} conversions per 100 attempts. The raw conversion rate repeats more (split-half r = {sh('third_rate')}) because it also carries how much distance a team faces, which is mostly its early-down offense.
4. **Red-zone TD rate over expected is {f['rz_label']}.** Split-half r = {sh('rz_oe')} and year to year {yy('rz_oe')}; it takes {kg('rz_oe')} to be half signal, so a full season is {100 * rz['rel_17']:.0f}% signal. On 2022-25 odd vs even weeks it is {rz['odd_even_2022_r']:.2f} ({rz['odd_even_2022_ci'][0]:.2f} to {rz['odd_even_2022_ci'][1]:.2f}): the weekly database's near-zero number came from a small sample, and over twenty seasons the true figure is small but above zero. On defense, within a season, third downs over expected allowed repeat at {sh('def_third_oe')} and red-zone TD rate over expected allowed at {sh('def_rz_oe')}, both closer to noise than the offense's numbers; year to year, red-zone TD rate over expected allowed repeats at {yy('def_rz_oe')}.
5. **Third-down skill is not just a good offense in disguise; red-zone results add nothing beyond the offense.** Predicting a team's third downs over expected in games {f['early_games'] + 1} on from games 1-{f['early_games']}, first-half third downs over expected carry a coefficient of {c(cb['t3_1c'], 2)} with first-half early-down EPA per play held fixed ({f['halves_team_seasons']} team-seasons, intervals resampling franchises). Out of sample (fit {f['eb_train']}, tested {f['eb_test']}), adding them lifts R² from {pr['third_next_vs_offense']['oos_r2_base']:.3f} to {pr['third_next_vs_offense']['oos_r2_full']:.3f}. For the red zone the same step moves R² from {pr['rz_next_vs_offense']['oos_r2_base']:.3f} to {pr['rz_next_vs_offense']['oos_r2_full']:.3f}.
6. **Regressing by empirical Bayes beats the raw number out of sample; for the red zone it does no better than assuming every team is average.** With k fit on {f['eb_train']} (k = {eb['third_oe']['k_train']:.0f} third downs and {eb['rz_oe']['k_train']:.0f} red-zone trips), forecasting games {f['early_games'] + 1} on from games 1-{f['early_games']} in {f['eb_test']} ({eb['third_oe']['n']} team-seasons): for third downs the regressed forecast changes the mean squared error, against the raw first-half number, by {c(eb['third_oe']['shrunk_minus_raw'], 4)} and against zero by {c(eb['third_oe']['shrunk_minus_zero'], 4)}; the slope actually seen is {eb['third_oe']['obs_slope']:.2f} ({eb['third_oe']['obs_slope_ci'][0]:.2f} to {eb['third_oe']['obs_slope_ci'][1]:.2f}) against the {eb['third_oe']['mean_reliability']:.2f} the model predicts. For the red zone: {c(eb['rz_oe']['shrunk_minus_raw'], 4)} against raw and {c(eb['rz_oe']['shrunk_minus_zero'], 4)} against zero, slope {eb['rz_oe']['obs_slope']:.2f} against {eb['rz_oe']['mean_reliability']:.2f} predicted.
7. **{wlead}** With first-half early-down EPA per play held fixed, each +0.05 of first-half third downs over expected (5 conversions per 100 attempts) goes with {0.05 * ce['t3_1c'][0]:+.3f} second-half offense EPA per play ({0.05 * ce['t3_1c'][1]:+.3f} to {0.05 * ce['t3_1c'][2]:+.3f}); red-zone over expected gives {c(ce['rz_1c'], 3)} per unit. Out of sample, second-half EPA per play R² goes from {pr['epa2']['oos_r2_base']:.3f} to {pr['epa2']['oos_r2_full']:.3f}. For second-half win %, with first-half point differential held fixed, the same +0.05 goes with {100 * 0.05 * cw['t3_1c'][0]:+.1f} points of win % ({100 * 0.05 * cw['t3_1c'][1]:+.1f} to {100 * 0.05 * cw['t3_1c'][2]:+.1f}) and red-zone over expected with {c(cw['rz_1c'], 2)} per unit; out-of-sample R² {pr['win2']['oos_r2_base']:.3f} to {pr['win2']['oos_r2_full']:.3f}. The raw correlation between a first-half third-down edge and the change in win % is {pr['r_t3_1_win_change'][0]:.2f} ({pr['r_t3_1_win_change'][1]:.2f} to {pr['r_t3_1_win_change'][2]:.2f}): the fade a reader sees is ordinary regression of a good first-half record, not a third-down bill coming due.
8. **{f['current_season']} through Week {f['through_week']}: {nm} {'is' if len(names) == 1 else 'are'} the most likely to fall back.** These are the teams whose third-down and red-zone results so far sit above expectation with a 95% interval clear of zero (listed alphabetically, not ranked). With {_games(cu['games_range'])} games played, a team's third downs over expected are {100 * cu['third_rel_range'][0]:.0f}-{100 * cu['third_rel_range'][1]:.0f}% signal and its red-zone rate {100 * cu['rz_rel_range'][0]:.0f}-{100 * cu['rz_rel_range'][1]:.0f}%. {'; '.join(_tdl_team(r) for r in fb)}.{up_txt} {no_reg}. Wins use {f['wins_per_point_per_game']:.4f} wins per point of margin per game, measured on the same team-season halves. `teams_{f['current_season']}.csv` has every team.

![Repeatability](repeatability.png)
![Calibration](third_down_calibration.png)
![Red zone](red_zone_start.png)
![Halves](halves.png)
![Teams](teams_{f['current_season']}.png)

## Method
- **Third downs.** Every third-down run or dropback with an EPA value (two-point tries and penalty no-plays out). A conversion is a first down (including one by penalty on the play) or an offensive touchdown on the play. The model is a logistic regression on log yards to go, flags for 3rd-and-1, 3rd-and-2 and 15 or more, yards beyond 10, goal to go, distance from the end zone, inside the 5, backed up inside the own 10, score margin (capped at 24) and its size, quarter, the fourth quarter times the margin, the last two minutes of a half, and the offense's early-down dropback rate over its earlier games that season (the league rate before its first game), so nothing in it uses the play's own outcome. It is tested on {f['model_test']} after fitting on {f['model_train']}; the team numbers use a refit on {f['model_train'].split('-')[0]}-{f['seasons'].split('-')[1]}.
- **Red-zone trips.** A trip is a drive with a scrimmage snap at the opponent's 20 or closer; its start is the yard line of the first such snap, and it counts as a touchdown when the drive ends in one. Expected touchdown chance is a logistic curve in the start yard line and its log, fit and tested the same way.
- **Over expected.** A team's conversions minus the sum of its expected chances, divided by attempts (trips for the red zone). Every season is centred on its league mean before any correlation, so a league-wide drift is not counted as a team trait. The team edges in the 2026 table are centred the same way, so they can differ slightly from a team's raw rate minus its expected rate. The over-expected values in the out-of-sample and empirical-Bayes tests come from the third-down model refit on all seasons, test seasons included; with about 17 league-level coefficients and every season centred, that leak is small, but it is there.
- **Repeatability.** Split-half r is the mean over {f['n_splits']} random splits of each team-season's games into halves; odd vs even weeks are a check. Year to year is a full season against the next. Intervals resample whole franchises ({f['boot_split']} draws over 20 splits for split-half r, {f['boot_r']:,} for the rest).
- **Regression toward the mean.** From a split-half r on halves of n trials, k = n(1 - r)/r, and a sample of n trials is n/(n + k) signal. The regressed estimate is that share of the observed edge; its interval comes from a normal prior whose spread is the true-level variance implied by the split-half r.
- **First half against second half.** A team's first {f['early_games']} games against the rest of its season; models are fit on {f['eb_train']} and scored on {f['eb_test']}, with coefficients and intervals from all seasons resampling franchises.
- **Points.** Third downs over expected times attempts per game times {f['value_conversion_epa']:.2f} EPA, plus red-zone over expected times trips per game times {f['value_rz_td_points']:.2f} points.

## Limits
- The third-down model has no opponent term, so a team that faced good third-down defenses looks a little worse than it is; the defense side shows that term would be small.
- The pass-rate input is the offense's early-down dropback rate, a choice that partly reflects talent; dropping it (yards to go only) barely changes the repeatability ({sh('third_oe_ytg')}).
- Red-zone expectation uses only where the trip starts, not down and distance at that snap, so a trip that starts on 3rd-and-goal from the 8 counts like a 1st-and-10 at the 8.
- Points per conversion and per red-zone touchdown are league averages; a conversion at midfield and one at the goal line are not worth the same.
- The 2026 table comes only from play-by-play through Week {f['through_week']}. It does not adjust for injuries, quarterback changes or the rest of each team's schedule.
- nflverse revises past play-by-play now and then, which can move these numbers slightly.

## Files
`stability.csv`, `team_seasons.csv`, `team_games.csv`, `halves.csv`, `third_down_calibration.csv`, `red_zone_calibration.csv`, `red_zone_by_start.csv`, `teams_<season>.csv`, `findings.json`
"""

def _tp_verdict(f):
    """The title follows the tests I set before looking, and says first whether the model could test them at all."""
    if not f["hypothesis_testable"]:
        return "inconclusive, because my win-probability model is not precise enough at one-point steps to grade the call"
    kick = f["hypothesis_kicking_costs_more"]; rep = f["card_split_half_r"][1] > 0
    a = ("coaches lose win probability by kicking when two is worth more" if kick else "my bet that kicking is the costly mistake failed")
    b = ("and a team's cost repeats" if rep else "but my bet that a team's cost repeats failed")
    return f"{a}, {b}"

def _tp_rate_lead(f):
    t = f["two_by_team"]
    era = "does not differ by era" if f["two_era_chi2_p"] >= 0.05 else "differs by era"
    team = "or by team" if t["chi2_p"] >= 0.05 else "but does differ by team"
    return f"A two-point try converts {pct(f['two_rate'][0], 1)} of the time, and the rate {era} {team}."

def _tp_value_lead(pv):
    k = pv["production"]["kick"]["overstatement"]; t = pv["production"]["two"]["overstatement"]
    ok = k[1] <= 0 <= k[2] and t[1] <= 0 <= t[2]
    return ("On average, the win-probability model values the try's points about right." if ok else
            "On average, the win-probability model misvalues the try's points.")

def _tp_spread(h):
    d = h["two"]["brier"]["league_rate_minus_with_spread"]
    return ("Adding the offense's pregame spread does not help out of sample" if d[2] <= 0 or d[1] <= 0 <= d[2] else
            "Adding the offense's pregame spread helps out of sample")

def _tp_holdout_lead(h):
    t = h["two"]; d = h["pat"]["brier"]["model_minus_league_avg"]
    inside = t["test_rate"][1] <= t["train_rate"] <= t["test_rate"][2]
    a = ("The two-point rate holds on seasons it never saw" if inside else "The two-point rate misses on seasons it never saw")
    b = {"better": "the extra-point model beats the league rate", "tie": "the extra-point model only ties the league rate and loses to a plain distance table",
         "worse": "the extra-point model loses to the league rate"}[_beats(d)]
    return f"{a}; {b}."

TP_LATE = {"up1": "up 1 after the touchdown", "tied": "tied after the touchdown", "down1": "down 1 after the touchdown", "down2": "down 2 after the touchdown"}

def two_point():
    f = F("16-two-point-decisions")
    h = f["holdout"]; t = f["two_by_team"]; pv = f["point_value"]; fl = h["flips"]; c = f["compliance"]; bq = f["by_quarter"]
    bg = f["bagged"]; rs = f["rate_sensitivity"]; sh = f["sheet"]; be = f["bench"]; bbq = be["by_quarter"]
    ls = {int(k): v for k, v in f["late_steps"].items()}; ld = f["late_decisions"]
    iv = lambda v, k=1: f"{100 * v[0]:.{k}f}% ({100 * v[1]:.{k}f}% to {100 * v[2]:.{k}f}%)"
    ivp = lambda v, k=1: f"{100 * v[0]:+.{k}f} points ({100 * v[1]:+.{k}f} to {100 * v[2]:+.{k}f})"
    ys = sorted(c, key=int); first, last_full, cur = ys[0], ys[-2], ys[-1]
    era = "; ".join(f"{k}: {iv(v[:3])} on {v[3]:,} tries" for k, v in f["two_by_era"].items())
    pk = h["pat"]; pb = pk["brier"]; tb = h["two"]["brier"]
    outside = (f"{_j(t['outside_95'])} fall outside the band where 95% of teams would land if every team had the league rate, against about {t['expected_outside']:g} by chance"
               if t["outside_95"] else f"no team falls outside the band where 95% of teams would land if every team had the league rate (about {t['expected_outside']:g} would by chance)")
    pvk, pvt = pv["production"]["kick"], pv["production"]["two"]; pho = pv["held_out"]["kick"]
    tot = sum(v[2] for v in bq.values()); early = bq["1"][2] + bq["2"][2]
    row = lambda x: f"{x[0]} ({x[1]:.2f}, 90% interval {x[2]:.2f} to {x[3]:.2f})"
    mc, lc = f["most_costly"], f["least_costly"]
    rep = f["card_split_half_r"][1] > 0
    card_read = ("It repeats enough to rank teams." if rep and f["card_split_half_r"][0] >= 0.5 else
                 "There is some signal, but read it as a description first." if rep else
                 "That is noise, so the card describes what the model charged and does not rank coaches.")
    co = f["costliest"]
    six = [x for x in co if x["qtr"] <= 2]
    step = lambda a, b: 100 * (ls[b][1] - ls[a][1])
    mstep = lambda a, b: 100 * (ls[b][4] - ls[a][4])
    mg_word = lambda m: "tied" if m == 0 else f"{'up' if m > 0 else 'down'} {abs(m)}"
    lrow = "; ".join(f"{mg_word(m)} ({ls[m][0]:,} plays): {pct(ls[m][1], 1)} won ({pct(ls[m][2], 1)} to {pct(ls[m][3], 1)}), model {pct(ls[m][4], 1)}" for m in sorted(ls, key=int))
    lds = "; ".join(f"{TP_LATE[k]}, model {v[0]:+.1f} and real win rates {v[1]:+.1f} ({v[2]:+.1f} to {v[3]:+.1f})" for k, v in ld.items())
    dis = f["late_decisions_disagree"]
    dis_txt = (f"The model and the real win rates point opposite ways {_j([TP_LATE[k] for k in dis])}, " if dis else "The model and the real win rates point the same way in all four, ")
    wide = all(v[2] < 0 < v[3] for v in ld.values())
    ag = be["agreed_top_states"]
    ag_txt = "; ".join(f"{'up' if m > 0 else 'down'} {abs(m)} after the touchdown and {'went for two' if c_ == 'two' else 'kicked'} ({n})" for m, c_, n in ag)
    top = co[0] if co else None
    top_txt = (f"{f'All {len(co)}' if len(six) == len(co) else f'{len(six)} of the {len(co)}'} of the model's costliest calls of {f['card_season']} are in the first half; the top one is {top['team']}'s "
               f"{'kick' if top['choice'] == 'kick' else 'two-point try'} at {top['score']} in quarter {top['qtr']} (Week {top['week']}, {top['game']}), charged {top['wp_lost']:.2f} points, "
               f"which the benchmark puts at {top['bench_gap']:.2f}.") if top else ""
    off = abs(mstep(-2, -1) - step(-2, -1)) > 3 or abs(mstep(2, 3) - step(2, 3)) > 3
    late_lead = (("Late in games, the model's one-point steps also miss" if off else "Late in games, the model's one-point steps roughly match real win rates")
                 + (", and the data are too thin to settle the calls." if all(v[2] < 0 < v[3] for v in ld.values()) else "."))
    overlap = ls[1][2] <= ls[2][3] and ls[2][2] <= ls[1][3]
    fg_txt = ("Up 1 and up 2 both lose to a field goal; the real rates there are within noise of each other, while the model puts "
              f"{mstep(1, 2):.1f} points between them. ") if overlap and abs(mstep(1, 2)) > 2 else ""
    hyp = ("Read finding 7 with that in mind: the share of charged win probability that comes from kicking is the model's answer, not a tested one, so my first bet is untested."
           if not f["hypothesis_testable"] else "The benchmark confirms most of the charged win probability, so finding 7 is a test of my first bet.")
    return f"""# 16 Two-Point Decisions: {_tp_verdict(f)}

**The question:** After a touchdown, kick the extra point or go for two? I wrote down two bets before I looked: that coaches still kick too often, so most of the win probability lost on try decisions comes from kicking when going for two was worth more, and that a team's cost on these calls repeats enough to rank teams. I scored every try after a touchdown from {f['seasons']} with the win-probability model from [study 02](../02-fourth-down-bot/), a league two-point rate and an extra-point model, and charged a call only when its miss survives the models' uncertainty. Study 02's next steps listed this question. Before reading the grades I checked whether the model can price the one-point steps a try decision turns on; it cannot, and most of this page is about why.
**Inspired by:** the two-point calculator in Ben Baldwin's [nfl4th](https://github.com/nflverse/nfl4th) and the old two-point charts coaches still carry, rebuilt here on my own model; Brett Kollmann, [Are analytics ruining football?]({YT}FOnQFk5qy-4) (judge the decision apart from the play). The smooth benchmark is Hal Stern's normal model of the final margin (1991).
**Data:** nflverse play-by-play {f['rate_seasons']} ({f['current_season']} through Week {f['through_week']}): {f['two_n']:,} two-point tries and {f['kick_n']:,} kicked extra points since the kick moved back to the 15 in 2015, and {f['n_tries']:,} tries after touchdowns in regulation from {f['seasons']} ({f['n_two']:,} of them two-point tries). The win-probability model is trained on 2006-{f['current_season'] - 1}.
**Code:** [`projects/two_point_decisions.py`](../../projects/two_point_decisions.py), using [`nflan/wp.py`](../../nflan/wp.py) and [`nflan/fourth.py`](../../nflan/fourth.py)

## What I found
1. **{_tp_rate_lead(f)}** Since 2015, {iv(f['two_rate'])} of {f['two_n']:,} two-point tries converted (95% Wilson interval). By era: {era}. A test that every era has the same rate gives p = {f['two_era_chi2_p']:.2f}, and the same test across seasons p = {f['two_season_chi2_p']:.2f}. Across the {t['teams']} teams ({t['seasons']}, {t['tries'][0]} to {t['tries'][1]} tries each) the test gives p = {t['chi2_p']:.2f}; the spread of true team rates is about {100 * t['true_sd']:.1f} points once coin-flip noise is taken out, and {outside}. A team's rate one season predicts its next at r = {f['two_team_yoy_r'][0]:.2f} ({f['two_team_yoy_r'][1]:.2f} to {f['two_team_yoy_r'][2]:.2f}, {f['two_team_yoy_pairs']} pairs of seasons with 3+ tries each). {_tp_spread(h)} (finding 3), so the bot uses one league rate for every team. A two is worth the same expected points as a kick at a {pct(f['two_breakeven_vs_pat'], 1)} rate, {'so in expected points alone the two is slightly ahead' if f['two_rate'][0] > f['two_breakeven_vs_pat'] else 'so in expected points alone the kick is ahead'}; everything else is in the win-probability model.
2. **Extra points are made {pct(f['pat_rate'][0], 1)} of the time{', more often under a roof' if f['pat_by_roof']['indoor'][0] > f['pat_by_roof']['outdoor'][0] else ''}{', and the rate has moved across seasons' if f['pat_season_chi2_p'] < 0.05 else ''}.** Of {f['kick_n']:,} kicked tries since 2015, {iv(f['pat_rate'])} were good. The model (distance, distance squared, roof) gives a standard {f['pat_distance']}-yard try {pct(f['pat_pred_33']['outdoor'], 1)} outdoors and {pct(f['pat_pred_33']['indoor'], 1)} under a roof; the raw rates are {pct(f['pat_by_roof']['outdoor'][0], 1)} ({f['pat_by_roof']['outdoor'][1]:,} kicks) and {pct(f['pat_by_roof']['indoor'][0], 1)} ({f['pat_by_roof']['indoor'][1]:,}). {'The make rate is not flat across seasons' if f['pat_season_chi2_p'] < 0.05 else 'The make rate is about flat across seasons'} (p = {f['pat_season_chi2_p']:.3f}); `rates_by_season.csv` has every season.
3. **{_tp_holdout_lead(h)}** Fit on {h['train']} and scored on {h['test']}: the two-point rate was {pct(h['two']['train_rate'], 1)} in training and {iv(h['two']['test_rate'])} on {h['two']['n_test']} test tries. Adding the offense's spread ({h['two']['spread_coef_per_point']:+.3f} log-odds per point) changes the Brier score by {tb['league_rate_minus_with_spread'][0]:+.4f} ({tb['league_rate_minus_with_spread'][1]:+.4f} to {tb['league_rate_minus_with_spread'][2]:+.4f}, league rate minus the spread model). On {pk['n_test']:,} test extra points the model predicted {pct(pk['predicted'], 1)} and {pct(pk['actual'], 1)} were made; its Brier score is {pb['model'][0]:.4f} ({pb['model'][1]:.4f} to {pb['model'][2]:.4f}) against {pb['league_avg'][0]:.4f} for the training seasons' league rate and {pb['distance_table'][0]:.4f} for a distance table, a difference of {pb['model_minus_league_avg'][0]:+.4f} ({pb['model_minus_league_avg'][1]:+.4f} to {pb['model_minus_league_avg'][2]:+.4f}). Almost every try is from {f['pat_distance']} yards, so distance has little to work with, and the test seasons made more kicks than the model expected. The rates barely move the answer: with the test seasons' {pct(rs['pat_recent_rate'], 1)} extra-point rate, {pct(rs['pat_recent']['recs_changed'], 1)} of recommendations change ({rs['pat_recent']['charged_flipped']} charged calls); with the two-point rate at the low or high end of its interval, {pct(rs['two_low']['recs_changed'], 1)} and {pct(rs['two_high']['recs_changed'], 1)} ({rs['two_low']['charged_flipped']} and {rs['two_high']['charged_flipped']} charged calls). Finding 10 shows the win-probability model moves it far more.
4. **{_tp_value_lead(pv)}** Made or missed is close to a coin the coach does not control, so the gap in real win rates between made and missed tries measures what the points are worth. On {pvk['made']['n']:,} made and {pvk['missed']['n']:,} missed extra points ({pv['production']['seasons']}), the model says the point is worth {100 * pvk['value_model']:.1f} win-probability points and the real gap is {100 * pvk['value_actual']:.1f}; model minus real is {ivp(pvk['overstatement'])}. For two-point tries ({pvt['made']['n']:,} made, {pvt['missed']['n']:,} missed) the model says {100 * pvt['value_model']:.1f} and the real gap is {100 * pvt['value_actual']:.1f}, a difference of {ivp(pvt['overstatement'])}. These seasons are in the model's training data; with the model trained through 2023 and only the {pv['held_out']['seasons']} tries, missed extra points won {100 * pho['missed']['resid'][0]:+.1f} points ({100 * pho['missed']['resid'][1]:+.1f} to {100 * pho['missed']['resid'][2]:+.1f}) against the model on {pho['missed']['n']} misses. That checks the average value of a point. A try decision turns on the step from one exact margin to the next, which findings 5 and 6 check.
5. **The model charges big misses where a smooth benchmark says the call is worth almost nothing.** In expected points the two options differ by {abs(2 * f['two_rate'][0] - f['pat_rate'][0]):.3f} points ({pct(f['two_rate'][0], 1)} x 2 against {pct(f['pat_rate'][0], 1)} x 1), so early in a game neither can be worth a full win-probability point. The benchmark (the final margin is normal around today's margin, standard deviation {be['sd']} points over a game) agrees: its largest go-for-two margin on any try is {bbq['1']['bench_max_abs']:.2f} points in the first quarter, {bbq['2']['bench_max_abs']:.2f} in the second and {bbq['3']['bench_max_abs']:.2f} in the third. Study 02's model puts {pct(bbq['1']['tree_1pt'])} of first-quarter tries, {pct(bbq['2']['tree_1pt'])} of second-quarter and {pct(bbq['3']['tree_1pt'])} of third-quarter tries at 1+ point (median {bbq['1']['tree_median_abs']:.2f}, {bbq['2']['tree_median_abs']:.2f} and {bbq['3']['tree_median_abs']:.2f}), and picks the same side as the benchmark on {pct(bbq['1']['same_side'])} of first-quarter tries. {pct(be['charged_bench_under_quarter_point'])} of the win probability it charges sits on calls the benchmark puts under a quarter of a point, and {pct(be['confirmed_share'], 1)} on calls the benchmark also puts at 1+ point. {top_txt} The cause is the trees' steps from one margin to the next at margins that are rare early in games; the refits share them, so they survive the uncertainty rule. {hyp}
6. **{late_lead}** With 1 to 5 minutes left, first and ten between the own 15 and 40, the team with the ball (2006-{f['current_season'] - 1}): {lrow}. Down 2 to down 1 the model adds {mstep(-2, -1):.1f} points and the real rate {step(-2, -1):.1f}; up 2 to up 3, {mstep(2, 3):.1f} against {step(2, 3):.1f}. {fg_txt}Fed those real rates instead of the model, the late try calls read: {lds}. {dis_txt}and {'every real-rate interval spans zero' if wide else 'not every real-rate interval spans zero'}, so even the plain data cannot call these spots yet.
7. **By the model's own grades, {pct(f['share_lost_from_kicking'])} of the charged win probability comes from kicking, {pct(early / tot if tot else 0)} of it in the first half.** I refit the win-probability model, the two-point rate and the extra-point model on {f['n_boot']} resamples of games; the typical try's go-for-two margin moves by {f['median_two_boost_se']:.2f} points (median standard error), and {pct(f['share_1pt_gaps_that_hold_up'])} of 1-point misses survive. {f['charged_calls']:,} calls are charged ({f['charged_kicked']:,} kicks, {f['charged_went']:,} two-point tries), {f['wp_lost_total']:,.0f} points in all, about {f['wp_lost_per_team_game'][last_full]:.2f} per team per game in {last_full}. By quarter (tries, charged, points): {'; '.join(f'Q{q}: {v[0]:,}, {v[1]:,}, {v[2]:,.0f}' for q, v in sorted(bq.items(), key=lambda x: int(x[0])))}. At a 0.5-point line {f['charged_by_line']['0.5']:,} calls would be charged, at 2 points {f['charged_by_line']['2.0']:,}; with the refit average as the point estimate, {bg['charged']:,} ({pct(bg['share_lost_from_kicking'])} from kicking). Only {be['agreed_calls']} calls ({be['agreed_lost']:.0f} points) are charged by both the model and the benchmark, all in the fourth quarter, and {pct(be['agreed_share_from_kicking'])} of those points come from kicking; the commonest are {ag_txt}. Those sit on the field-goal key numbers that finding 6 says neither model prices well.
8. **By the model's clear spots, teams went for two in {pct(c[last_full]['went'][0])} of clear go-for-two spots in {last_full}{', but the spots are mostly the model' + chr(39) + 's steps' if not f['hypothesis_testable'] else ''}.** In clear go-for-two spots (1+ point, holding in 95% of refits) teams went for two {iv(c[first]['went'], 0)} of the time in {first} ({c[first]['clear_two']} spots) and {iv(c[last_full]['went'], 0)} in {last_full} ({c[last_full]['clear_two']} spots); {cur} so far {iv(c[cur]['went'], 0)} ({c[cur]['clear_two']}). In clear kick spots they went for two anyway {iv(c[first]['went_anyway'], 0)} in {first} and {iv(c[last_full]['went_anyway'], 0)} in {last_full}. Across all tries the two-point share went from {pct(c[first]['two_share_all'])} to {pct(c[last_full]['two_share_all'])}.
9. **The call sheet keeps only the calls both models agree on.** For even teams in the fourth quarter, down 2 with 2 minutes left, going for two is worth {sh['down2_2min']:+.1f} points against the kick; down 1 with a minute left, {sh['down1_1min']:+.1f}; down 8 with 10 minutes left, {sh['down8_10min']:+.1f}; up 5 with 10 minutes left, {sh['up5_10min']:+.1f}. Of the sheet's {f['sheet_cells']} cells, {f['sheet_sure_two_cells']} say go for two and {f['sheet_sure_kick_cells']} say kick with both the refits and the benchmark on that side; the rest are left blank. Tied in the first quarter, the model alone puts going for two at {f['sanity_first_quarter_tied_boost']:+.2f} points, which finding 5 says is the model, not football.
10. **The answer depends on which seasons train the win-probability model, not on the rates.** With the two rates fit on {h['train']} only, {iv(fl['rates'])} of the {fl['n']:,} tries of {h['test']} ({fl['games']} games) change recommendation, all close calls (median margin {fl['median_margin_flipped']:.2f} points against {fl['median_margin_all']:.2f} for all tries; {fl['counted_flipped']} of {fl['counted']:,} counted calls flip). Charged calls: {fl['charged_prod']:,} with the production bot, {fl['charged_held']:,} held out, {fl['charged_both']:,} in both. With the win-probability model also held to 2006-2023, {iv(fl['rates_and_wp'])} of recommendations change.
11. **{f['card_season']} team card (regular season): a description of what the model charged, not a ranking.** Most win probability charged per game: {row(mc[0])}, {row(mc[1])}, {row(mc[2])}. Least: {row(lc[-1])}, {row(lc[-2])}, {row(lc[-3])}. Odd weeks against even weeks of the same season, r = {f['card_split_half_r'][0]:.2f} ({f['card_split_half_r'][1]:.2f} to {f['card_split_half_r'][2]:.2f}, {f['card_team_seasons']} team-seasons); one season to the next, r = {f['card_yoy_r'][0]:.2f} ({f['card_yoy_r'][1]:.2f} to {f['card_yoy_r'][2]:.2f}, {f['card_yoy_pairs']} pairs). {card_read} {f['card_teams_clear_of_median']} of 32 teams have a 90% interval that clears the league median this season. The tables below list the ten costliest calls of {f['card_season']} by the model, with the benchmark's view of each, and the calls both charge.

![Call sheet](call_sheet.png)
![Rates](rates_by_season.png)
![Teams](two_point_by_team.png)
![Held out](holdout_rates.png)
![Compliance](compliance.png)
![Card](team_card.png)

## How the bot works
- **Win probability:** study 02's model and code (`nflan/wp.py`): gradient-boosted trees on score, clock, field position, down and distance, timeouts, the second-half kickoff and the pregame spread, monotone in score, trained on 2006-{f['current_season'] - 1} with the same settings. Its out-of-sample test is repeated here: trained through 2023, Brier {f['wp']['brier_ours']:.4f} on {f['wp']['test_plays']:,} plays of 2024-25, against {f['wp']['brier_nflfastR']:.4f} for nflfastR on the same plays (nflverse revises its win-probability column now and then, so this can differ a little from study 02's page).
- **After the try:** the other team receives a kickoff and starts at the season's average drive start (study 02's table), first and ten, with the score changed by 0, 1 or 2 and a few seconds off the clock for the kickoff. The try itself is untimed.
- **Kick:** P(make) x WP(+1) + (1 - P(make)) x WP(+0), with P(make) from the extra-point model at {f['pat_distance']} yards and the game's roof.
- **Go for two:** P(convert) x WP(+2) + (1 - P(convert)) x WP(+0), with P(convert) the league rate since 2015 ({pct(f['two_rate'][0], 1)}).
- **Grading:** study 02's rule. A call is charged its gap to the better option only when the gap is {f['charge_line']:g}+ win-probability point and its 5th percentile across the {f['n_boot']} refits is above zero. A clear spot is one where one option is worth {f['charge_line']:g}+ point more and stays ahead in 95% of refits.
- **Benchmark:** the same arithmetic with win probability from a normal final margin, mean today's margin and standard deviation {be['sd']} x the square root of the share of the game left, a tie counted as half a win. It knows nothing of possession or field goals, which is why it is a check and not a replacement.
- **Team card:** charged points per game, regular season, every game a team played (games without a charged call count as zero), with a 90% interval from resampling the team's games. Repeatability: odd against even weeks and season to season, full seasons {f['seasons'][:4]}-{f['current_season'] - 1}, 95% intervals from resampling teams.

## Limits
- The main one is finding 5: the win-probability trees step unevenly from one margin to the next at margins that are rare in the data, and the refits share those steps, so the uncertainty rule does not catch them. The grades on this page are the model's, and I do not read them as coaching errors.
- One average offense and kicker: the bot knows the roof but not the team's short-yardage offense, its kicker, the weather or the play it has ready. Teams' two-point rates do not differ measurably, but on {t['tries'][0]} to {t['tries'][1]} tries a team a real gap of several points would hide.
- Teams choose when to go for two, so the league rate comes from the spots coaches picked (mostly late and behind), not from a random sample of tries.
- The win-probability model is trained through {f['current_season'] - 1}, so tries from {f['seasons'][:4]}-{f['current_season'] - 1} are scored in sample and only {f['current_season']} is out of sample.
- Penalties that move the try (a two from the 1, a 48-yard extra point) are scored as standard tries from the usual spots. The extra-point model is poor beyond 42 yards (few kicks), which the bot never uses.
- Overtime tries are left out, the drive start after the kickoff is a season average, and a defensive return of a failed try is not modeled.

## Files
`tries_scored.parquet`, `costliest_calls_current_season.csv`, `team_card.csv`, `compliance_by_season.csv`, `call_sheet.csv`, `rates_by_season.csv`, `two_point_by_team.csv`, `holdout_pat_calibration.csv`, `holdout_tries.parquet`, `findings.json`
"""

def _sy_line_lead(f):
    """Finding 6's lead, written from where each break-even puts the go line for a run and for a sneak."""
    ep, wp, n = f["go_line"]["deepest_go_ep"], f["go_line"]["go_spots_wp"], f["go_line"]["spots"]
    if ep["run"] and ep["run"] >= 99:
        a = "On 4th and 1 the sneak hardly moves the go line, because on expected points even a handoff clears the break-even everywhere"
    elif (ep["league_sneak"] or 0) > (ep["run"] or 0):
        a = f"On 4th and 1 a sneak moves the expected-points go line back {(ep['league_sneak'] or 0) - (ep['run'] or 0)} yards"
    else:
        a = "On 4th and 1 a sneak does not move the expected-points go line"
    b = f"; on study 02's more cautious win-probability model a run clears it at {wp['run']} of {n} yard lines and a league sneak at {wp['league_sneak']}"
    return a + b

def _sy_verdict(f):
    """The title follows the result: is the sneak the best short-yardage play, and is the Eagles' sneak better than other teams'?"""
    best = max(f["adjusted"], key=lambda k: f["adjusted"][k][0]) == "sneak" and f["sneak_minus_run"][1] > 0
    phi = f["eagles"]["push_era"]["perm_p"] < 0.05 and f["eagles"]["push_era"]["diff_adjusted"][1] > 0
    a = "the sneak beats every other short-yardage play" if best else "the sneak is not clearly the best short-yardage play"
    b = ("and the Eagles' version is better still" if phi else
         "but the Eagles' sneak is not measurably better than other teams' (my bet on an Eagles edge failed); their edge was calling it more")
    return f"{a}, {b}"

def short_yardage():
    f = F("17-short-yardage")
    ad = f["adjusted"]; sr = f["sneak_minus_run"]; sp = f["sneak_minus_pass"]; sq = f["sneak_minus_qb_run"]; rw = f["raw"]
    sl = f["slices"]; rob = f["robustness"]; dc = f["definition_check"]; us = f["usage"]; eg = f["eagles"]; pe = eg["push_era"]; al = eg["all"]
    tp = f["teams_push_era"]; stb = f["stability"]; sw = f["swing"]; v = f["value"]; vb = f["value_basis"]; gl = f["go_line"]; fc = f["fourth_calls"]
    rs = f["rule_status"]; nw = f["news"]; last = f["current_season"]; push = f["push_from"]
    P = lambda x, d=1: f"{100 * x:.{d}f}%"
    pts = lambda x, d=1: f"{100 * x:+.{d}f}"
    iv = lambda t, d=1: f"{pts(t[0], d)} points (95% interval {pts(t[1], d)} to {pts(t[2], d)})"
    yrs = sorted(us, key=int)
    pyrs = [y for y in yrs if push <= int(y) < last]
    phi_sh = [us[y]["phi_share_1yd"] for y in pyrs]; lg_sh = [us[y]["league_share_1yd"] for y in pyrs]
    lg_pg = sum(us[y]["league_sneaks_per_team_game"] for y in pyrs) / len(pyrs)
    rob_other = [r for r in rob if not r["version"].startswith("all plays")]
    vr = v["league_sneak_vs_run"]; vp = v["phi_vs_league_sneak"]; vt = v["phi_vs_run"]
    lg_season = vr["wins_per_season"] * lg_pg / vb["phi_sneaks_per_game"]
    phi_better = pe["perm_p"] < 0.05 and pe["diff_adjusted"][1] > 0
    ep_d = gl["deepest_go_ep"]; w30 = gl["wp_own_30"]
    own30 = f" (at the own 30: {100 * w30[0]:.1f}% after converting against {100 * w30[1]:.1f}% after the best kick)" if w30[1] >= w30[0] else ""
    yd = lambda y: "nowhere" if y is None else ("anywhere on the field" if y >= 99 else (f"inside the opponent's {y}" if y <= 50 else f"from the offense's own {100 - y} forward"))
    src = "; ".join(f"{n} ({d}, [link]({u}))" for n, d, u in rs["sources"])
    return f"""# 17 Short Yardage: {_sy_verdict(f)}

**The question:** the Eagles made the quarterback push sneak (the "tush push") famous, and the league spent two offseasons arguing about banning it. What is a quarterback sneak worth? On 3rd and 4th down with 1 or 2 yards to go, does it convert more often than a handoff or a pass once the situation is held fixed; how much better is the Eagles' version than everyone else's; and what is the difference worth in points, wins and fourth-down decisions? My hypothesis going in had two parts: the sneak is the best short-yardage play, and the Eagles' push sneak is a repeatable edge over other teams' sneaks. {"Both held." if phi_better else "The first held; the second failed."}
**Inspired by:** the public argument over the play, from the Packers' 2025 proposal to ban it to its survival in 2026; the fourth-down method is [study 02](../02-fourth-down-bot/).
**Data:** nflverse play-by-play {f['seasons']} ({f['n_plays']:,} third and fourth downs with 1-2 yards to go in {f['n_games']:,} games; {last} through Week {f['current_through_week']}), the nflverse players table (positions), and for the go/kick line the win-probability and kick models of [study 02](../02-fourth-down-bot/), refit here with the same code on 2006-{last - 1} (win probability) and 2016-{last} (conversion, field goals, punts). Rule status and roster news checked {rs['checked']}.
**Code:** [`projects/short_yardage.py`](../../projects/short_yardage.py). Builds on [study 02](../02-fourth-down-bot/) (`nflan/wp.py`, `nflan/fourth.py`).

## What I found
1. **A sneak converts {P(ad['sneak'][0], 0)} of the time in the same situations where a non-QB run converts {P(ad['run'][0], 0)} and a pass {P(ad['pass'][0], 0)}.** Holding distance, field position, down, the pregame spread and season fixed (a logit, every play then scored as each play type), the sneak beats a non-QB run by {iv(sr)}, a pass by {iv(sp)} and other quarterback designed runs by {iv(sq)}. Intervals resample whole games ({f['n_boot']} draws). Raw, on 1 yard to go: sneaks {P(rw['sneak_1'][0])} of {rw['sneak_1'][3]:,} (95% interval {P(rw['sneak_1'][1])} to {P(rw['sneak_1'][2])}), non-QB runs {P(rw['run_1'][0])} of {rw['run_1'][3]:,}, passes {P(rw['pass_1'][0])} of {rw['pass_1'][3]:,}. In `robustness_sneak_edge.csv` I refit the edge on sneaks and non-QB runs only (the main version there is {rob[0]['edge'] * 100:+.1f} points on {rob[0]['n']:,} plays, against {100 * sr[0]:+.1f} on all {f['n_plays']:,} plays above); the edge holds in all {len(rob_other)} other versions ({min(r['edge'] for r in rob_other) * 100:+.1f} to {max(r['edge'] for r in rob_other) * 100:+.1f} points; the Eagles left out, {push}-{last} only, strict up-the-middle sneaks, goal line left out, botched under-center snaps counted as failed sneaks, and others), and {sum(r['lo'] > 0 for r in rob)} of {len(rob)} intervals are above zero.
2. **It holds on 4th down and at the goal line; at 2 yards there are too few sneaks to say.** On 4th down the sneak beats a non-QB run by {iv(sl['4th_down']['sneak_minus_run'])} ({sl['4th_down']['n_sneak']} sneaks); at the 1- or 2-yard line by {iv(sl['goal_line']['sneak_minus_run'])} ({sl['goal_line']['n_sneak']} sneaks), where everything converts less. On 2 yards to go teams called only {sl['2_yards']['n_sneak']} sneaks in {f['seasons']}, and the edge there is {iv(sl['2_yards']['sneak_minus_run'])}: not distinguishable from zero.
3. **The Eagles called a sneak on {P(min(phi_sh), 0)} to {P(max(phi_sh), 0)} of their 3rd- and 4th-and-1 plays from {pyrs[0]} to {pyrs[-1]}; the rest of the league, {P(min(lg_sh), 0)} to {P(max(lg_sh), 0)}.** That is {min(us[y]['phi_sneaks_per_game'] for y in pyrs):.1f} to {max(us[y]['phi_sneaks_per_game'] for y in pyrs):.1f} sneaks a game against {min(us[y]['league_sneaks_per_team_game'] for y in pyrs):.2f} to {max(us[y]['league_sneaks_per_team_game'] for y in pyrs):.2f} for the average other team. Before {push} the Eagles' share was {P(min(us[y]['phi_share_1yd'] for y in yrs if int(y) < push), 0)} to {P(max(us[y]['phi_share_1yd'] for y in yrs if int(y) < push), 0)}. The league's share has crept up, to {P(us[str(last)]['league_share_1yd'], 0)} in {last}, with {us[str(last)]['teams_10plus_sneaks']} teams at 10 or more sneaks so far. The Eagles have {us[str(last)]['phi_sneaks']} sneaks in {last} ({P(us[str(last)]['phi_share_1yd'], 0)} of 3rd/4th-and-1 plays): {nw['phi_qb']} (news checked {nw['checked']}).
4. **The Eagles' sneak converts about as often as other teams' sneaks; the gap is not beyond chance.** From {push} to {last} the Eagles converted {pe['phi_conv']} of {pe['phi_n']} sneaks, {P(pe['phi_rate'])} (95% interval {P(pe['phi_ci'][0])} to {P(pe['phi_ci'][1])}), and other teams {P(pe['other_rate'])} of {pe['other_n']:,} ({P(pe['other_ci'][0])} to {P(pe['other_ci'][1])}). The raw gap is {iv(pe['diff'])}; holding distance, field position, down, spread and season fixed it is {iv(pe['diff_adjusted'])}. Shuffling the Eagles label within season and distance ({f['n_perm']:,} shuffles) gives a gap this large {P(pe['perm_p'], 0)} of the time (p = {pe['perm_p']:.2f}). Over {f['seasons']} it is {iv(al['diff_adjusted'])}, p = {al['perm_p']:.2f}. Across the {tp['teams_10plus']} teams with 10+ sneaks since {push}, sneak rates spread no more than binomial chance would spread them (chi-square {tp['chi2']:.1f} on {tp['df']} degrees of freedom, p = {tp['p']:.2f}), and after shrinking each team toward the league the Eagles rank {tp['phi_rank_shrunk']} of {tp['n_teams']}{', behind ' + ' and '.join(x[0] for x in tp['top3_shrunk'][:tp['phi_rank_shrunk'] - 1]) if 1 < tp['phi_rank_shrunk'] <= 3 else ''}. A team's sneak rate shows no sign of repeating: year to year r = {stb['yoy_r'][0]:+.2f} (95% interval {stb['yoy_r'][1]:+.2f} to {stb['yoy_r'][2]:+.2f}; {stb['pairs']} team-season pairs with {stb['min_sneaks']}+ sneaks), odd weeks against even weeks r = {stb['split_half_r']:+.2f} ({stb['split_half_teams']} teams). By the stability rule I hold every study to, a team's sneak rate is not a skill I can measure yet, so I do not rank or price it. What the Eagles had that others did not was the willingness to call it ({tp['phi_n']} sneaks since {push}; next most, {tp['next_most_sneaks'][0]} with {tp['next_most_sneaks'][1]}).
5. **The sneak is worth about {vr['wins_per_season']:.2f} wins a season at the Eagles' volume{', almost all of it from the play, not from the Eagles' if abs(vp['wins_per_season']) < vr['wins_per_season'] / 2 else ''}.** A conversion on these downs is worth {sw['ep_3rd']:.1f} expected points on 3rd down and {sw['ep_4th']:.1f} on 4th (nflfastR's EP model: average EPA of a converted play minus a failed one), and {100 * sw['wp_mean_3rd']:.1f} and {100 * sw['wp_mean_4th']:.1f} win-probability points (study 02's win-probability model: first down past the sticks against the next state). On the Eagles' own {vb['phi_sneaks']} sneaks in regulation since {push} ({vb['phi_sneaks_per_game']:.2f} a game; average swing {100 * vb['phi_mean_wp_swing']:.1f} WP points, {vb['phi_mean_ep_swing']:.1f} EP), the league sneak's {100 * vr['edge']:.1f}-point edge over a non-QB run is worth {vr['wp_pts_per_attempt']:.2f} WP points and {vr['ep_per_attempt']:.2f} points an attempt, {vr['wp_pts_per_game']:.2f} WP points a game, and {vr['wins_per_season']:.2f} wins a season (95% interval {vr['wins_per_season_ci'][0]:.2f} to {vr['wins_per_season_ci'][1]:.2f}), or {vr['points_per_season']:.0f} points. The Eagles' extra edge over other teams' sneaks adds {vp['wins_per_season']:+.2f} wins ({vp['wins_per_season_ci'][0]:+.2f} to {vp['wins_per_season_ci'][1]:+.2f}). At the average other team's volume ({lg_pg:.2f} sneaks a game) the same play is worth about {lg_season:.2f} wins a season. The intervals carry the uncertainty in the conversion edge only, not in the win-probability model.
6. **{_sy_line_lead(f)}** On 4th and 1 (tied, second quarter, even teams), going pays when the conversion chance beats a break-even. On expected points the break-even is {P(gl['breakeven_ep_at']['70'], 0)} at the offense's own 30, {P(gl['breakeven_ep_at']['50'], 0)} at midfield and {P(gl['breakeven_ep_at']['25'], 0)} at the opponent's 25, so a non-QB run ({P(gl['p_run_1'], 0)}) says go {yd(ep_d['run'])} and a league sneak ({P(gl['p_league_sneak_1'], 0)}) or the Eagles' ({P(gl['p_phi_sneak_1'], 0)}) says go {yd(ep_d['league_sneak'])}. Study 02's win-probability model puts the break-even at {P(gl['breakeven_wp_at']['50'], 0)} at midfield and {P(gl['breakeven_wp_at']['25'], 0)} at the opponent's 25, and in {gl['own_half_spots_wp_never_go']} of the {gl['own_half_spots']} spots in the offense's own half it values a punt above even a sure conversion{own30}. On that model a league sneak says go at {gl['go_spots_wp']['league_sneak']} of the {gl['spots']} yard lines and the Eagles' sneak at {gl['go_spots_wp']['phi_sneak']}, against {gl['go_spots_wp']['run']} for a run. I count yard lines because that break-even is jagged and moves between builds (it was 82% at midfield with the data through Week 14), so I would not read a single spot off it. {'I read the own-half part of that line as a weakness of my win-probability model, which gives too little value to field position there, not as football advice; it goes into study 02' + chr(39) + 's next version. ' if gl['own_half_spots_wp_never_go'] else ''}On the {fc['n']:,} real 4th-and-1 spots since {f['seasons'][:4]}, study 02's bot says go on {P(fc['go_share_model'], 0)} with its own conversion model (average {P(fc['mean_p_model'], 0)}), and on {P(fc['go_share_league_sneak'], 0)} when the chance is a league sneak's; the Eagles went for it on {P(fc['went_phi_push_era'], 0)} of their {fc['phi_push_era_n']} 4th-and-1s since {push}, other teams on {P(fc['went_league_push_era'], 0)}.
7. **The push sneak is legal in {last}.** In 2025 it stayed {rs['status_2025']} ({rs['vote_2025_for']}-{rs['vote_2025_against']} in favor of the ban, {rs['votes_needed']} votes needed). In {last} it is still {rs['status_2026']}. Sources: {src}. Checked {rs['checked']}.

![Conversion](conversion_by_play_type.png)
![Usage](usage_by_season.png)
![Eagles](eagles_vs_league.png)
![Teams](team_funnel.png)
![Go line](go_line.png)

## Method
- **Plays:** 3rd and 4th downs with 1 or 2 yards to go, {f['seasons']}, regular season and playoffs, runs and passes (kneels and spikes out; plays wiped out by a penalty are not in the play-by-play as runs or passes, so a sneak erased by a false start is not counted). Converted = gained the distance or scored, the same rule as study 02's conversion model.
- **QB sneak:** a designed run (not a scramble) by a player listed at quarterback in the nflverse players table, from under center (`shotgun` = 0), charted up the middle or through a guard gap, on 1-2 yards to go. Other quarterback designed runs (outside the guards, or from shotgun) are their own group; scrambles and sacks count as passes, because a pass was called. The play-by-play has no formation or push flag, so a sneak with a push and one without look the same.
- **How good is the definition:** of {dc['sneaks']:,} sneaks, {dc['middle']:,} are charted up the middle and {dc['guard_gap']} through a guard gap; {dc['sneaks_gaining_5plus']} ({P(dc['share_5plus'])}) gained 5+ yards, a rough upper bound on designed keepers caught by the definition. The play text names a sneak only {dc['desc_says_sneak']} times and not since {dc['desc_says_sneak_last']}, so text cannot be the definition. Left out: {dc['under_center_qb_runs_outside_guards']} under-center quarterback runs outside the guards ({P(dc['outside_runs_gaining_5plus_share'], 0)} of them gained 5+ yards, so many are keepers, not sneaks), {dc['shotgun_qb_inside_runs']} inside runs from shotgun, and {dc['under_center_qb_runs_no_location']} under-center quarterback plays with no charted direction (converted {P(dc['no_location_converted'], 0)}; mostly fumbled or aborted snaps), which one robustness version counts as failed sneaks. I read the sample in `sneak_definition_sample.csv` ({dc['sample_counted']} counted sneaks, {dc['sample_excluded']} under-center quarterback runs not counted) against the play text.
- **Adjusted rates:** a logit of conversion on play type with 1 or 2 yards to go, field position (goal line 1-2, 3-10, 11-50, own half), 4th down, the offense's pregame spread and season. Each play is then scored as every play type and the predictions averaged, so the rates compare play types in the same mix of situations. Intervals resample whole games. `models.txt` has the same model with errors clustered by game.
- **The Eagles against other teams:** the same adjustment among sneaks with an Eagles indicator; a game bootstrap; a permutation test that shuffles the Eagles label within season and distance; a chi-square test of whether teams' sneak rates (teams with 10+ sneaks) spread more than binomial chance; empirical-Bayes shrinkage toward the league; year-to-year and odd/even-week correlations of team sneak rates.
- **Value:** points: the edge in conversion chance x the average EPA of a converted play minus a failed one (by down). Win probability: for each of the Eagles' sneaks, study 02's win-probability model after a first down past the sticks (its median extra yards) minus after a failure (4th down: the other team takes over at the spot; 3rd down: 4th down at the same spot). Per game uses the Eagles' sneaks per game since {push}; per season multiplies by 17.
- **Go line:** for a 4th-and-1 state at every yard line, break-even = (best kick - fail) / (convert - fail), from study 02's win-probability model and its field-goal and punt models, and again on expected points (EP of a 1st-and-10 by yard line from the play-by-play, {f['seasons'][:4]}-{last - 1}).
- **Rule status and names:** checked against news on {rs['checked']} (sources in finding 7).

## Limits
- Play type is the offense's choice. Teams sneak when the quarterback and line suit it and the yard to gain is short, which can flatter the sneak; holding the distance in whole yards does not tell a long 1 from inches.
- Defenses know a sneak is likely on 3rd and 1 and still lose to it most of the time; a team that sneaked on every short down might see a different defense.
- The definition will miss sneaks charted outside a guard and catch a few quarterback draws from under center; the robustness versions move the edge by a few points at most. It also reads a player's position from the current nflverse players table, so a quarterback now listed elsewhere (Taysom Hill is listed at tight end) has his under-center sneaks counted as non-QB runs; that moves a few dozen plays out of 16,000.
- Plays wiped out by penalties are not counted, so a sneak that drew a false start or an offside is missing in both directions.
- The value intervals carry the conversion-edge uncertainty only. Study 02's win-probability model compresses the value of field position in the offense's own half (finding 6), so the win values are a floor next to the expected-points ones.
- {last} is partial (through Week {f['current_through_week']}), and the Eagles' {last} sneaks are few because their starting quarterback is out.

## Files
`conversion_by_play_type.csv`, `robustness_sneak_edge.csv`, `usage_by_season.csv`, `sneak_conversion_by_season.csv`, `team_sneaks_push_era.csv`, `go_line_4th_and_1.csv`, `fourth_and_one_calls.csv`, `ep_first_and_ten.csv`, `sneak_definition_sample.csv`, `models.txt`, `findings.json`
"""


def _sc_verdict(f):
    """The title follows the result: how much of CPOE is separation, and does the tracking version forecast better?"""
    small = f["explain"]["oos_r2_sep"] < 0.05
    better = f["forecast"]["diff"]["ngs_minus_box"][1] > 0
    a = "separation belongs to the receiver and explains little of a quarterback's CPOE" if small else "a quarterback's CPOE is partly his receivers' separation"
    b = "and the tracking version forecasts better" if better else "and the tracking version of CPOE does not forecast a quarterback better"
    return f"{a}, {b}"


def separation_cpoe():
    f = F("18-separation-cpoe")
    cp = f["catch_point"]; ex = f["explain"]; tc = f["two_cpoe"]; fo = f["follow"]; rp = f["repeat"]; fc = f["forecast"]; rb = f["robust_2018_2024"]
    last = f["current_season"] - 1; cur = f["current_season"]; bl = f["boards"][str(last)]; bc = f["boards"][str(cur)]
    iv = lambda v, d=2: f"{v[0]:.{d}f} (95% interval {v[1]:.{d}f} to {v[2]:.{d}f})"
    ivs = lambda v, d=3: f"{v[0]:+.{d}f} (95% interval {v[1]:+.{d}f} to {v[2]:+.{d}f})"
    P = lambda x, d=0: f"{100 * x:.{d}f}%"
    bins = cp["bins"]; lo_bin, hi_bin = list(bins)[0], list(bins)[-1]
    rv, qb = fo["receivers"], fo["qbs"]
    nm = lambda rows: ", ".join(f"{r[0]} ({r[1]}, {r[2]:+.1f})" for r in rows)
    held = "failed" if (fc["diff"]["ngs_minus_box"][1] <= 0 and ex["oos_r2_sep"] < 0.05) else "held in part"
    return f"""# 18 Separation and CPOE: {_sc_verdict(f)}

**The question:** CPOE (completion percentage over expected) is the public quarterback accuracy number. nflfastR's CPOE is built from play-by-play: how far the ball went, where it went, down, distance and the game state. It cannot see how open the receiver was. The NFL's Next Gen Stats (NGS) CPOE is built from player tracking, so its expected completion rate knows the separation between the receiver and the nearest defender when the ball arrives, the pass rush and the quarterback's movement. The common argument I test: box-score CPOE credits quarterbacks for open receivers, and the tracking version, which sees separation, is the better quarterback number. It {held}.
**Inspired by:** the public completion-probability models of [nflfastR](https://github.com/nflverse/nflfastR) (Sebastian Carl and Ben Baldwin) and Next Gen Stats ([introduced for 2018](https://www.nfl.com/news/next-gen-stats-introduction-to-completion-probability-0ap3000000964655), [rebuilt for 2025](https://www.nfl.com/news/next-gen-stats-new-advanced-metrics-you-need-to-know-for-the-2025-nfl-season)), and the Big Data Bowl work on receiver separation.
**Data:** nflverse play-by-play {f['seasons']} (nflfastR's completion probability `cp` and `cpoe`, and EPA; {f['attempts']:,} regular-season pass attempts), and nflverse's copy of the NFL Next Gen Stats passing and receiving tables, season and weekly rows ({cur} through Week {f['through_week']}, used only for the current board). Separation is NGS's average distance in yards from the receiver to the nearest defender at the moment of the catch or the incompletion, from the player-tracking chips. NGS posts a receiver's weekly row only when he had 5+ targets that week, so {P(f['sep_coverage'])} of attempts ({f['attempts_with_sep']:,}) carry their target's separation for that game. Quarterbacks are the {f['qb_seasons']} NGS-qualified quarterback-seasons ({f['qbs']} passers, median {f['qb_att_median']} attempts). Pulled {f['pulled'].get('ngs_passing.parquet', '')}.
**Code:** [`projects/separation_cpoe.py`](../../projects/separation_cpoe.py); frame-level x-y functions for the next step in [`nflan/tracking.py`](../../nflan/tracking.py).

## What I found
1. **At the catch point, each yard of separation adds {cp['cpoe_per_yard'][0]:.1f} points of CPOE.** Over {f['receiver_games']:,} receiver-games ({f['receiver_game_targets']:,} targets), a receiver's catch rate over nflfastR's expectation rises {iv(cp['cpoe_per_yard'], 1)} points per yard of his average separation that game (target-weighted slope, interval resampling receivers). Under 1 yard he caught {P(bins[lo_bin]['catch_rate'])} of {bins[lo_bin]['targets']:,} targets against {P(bins[lo_bin]['exp_rate'])} expected ({bins[lo_bin]['cpoe']:+.1f} points); at {hi_bin} yards, {P(bins[hi_bin]['catch_rate'])} of {bins[hi_bin]['targets']:,} against {P(bins[hi_bin]['exp_rate'])} ({bins[hi_bin]['cpoe']:+.1f}). The catch rate itself rises {cp['cpoe_per_yard'][0] + cp['xcomp_per_yard']:.1f} points per yard; nflfastR's expected rate catches {cp['xcomp_per_yard']:.1f} of those, because open receivers tend to be on shorter, easier throws, and misses the other {P(cp['cpoe_per_yard'][0] / (cp['cpoe_per_yard'][0] + cp['xcomp_per_yard']))}. Cushion at the snap, measured before the play develops, barely moves CPOE (r = {cp['cushion_r']:.2f}, against {cp['sep_r']:.2f} for separation).
2. **Across quarterback-seasons, the separation of his targets explains {P(ex['r2_sep'][0], 1)} of box-score CPOE, and nothing out of sample.** In sample the R² is {iv(ex['r2_sep'], 3)}, resampling quarterbacks, at {ex['slope_sep'][0]:.1f} points of CPOE per yard of separation; with NGS aggressiveness (the share of his throws into a window under a yard) added, {P(ex['r2_sep_aggr'][0], 1)}. Fit on {f['train']} and scored on {int(f['train'].split('-')[1]) + 1}-{last}, separation's R² is {ex['oos_r2_sep']:+.3f}: it predicts a quarterback's CPOE worse than the league average does. A quarterback's targets do not vary much in separation over a season (SD {f['sd']['sep']:.2f} yards between quarterbacks against {cp['sep_sd']:.2f} between receiver-games), so it cannot carry much of a {f['sd']['cpoe']:.1f}-point spread in CPOE.
3. **Box-score and tracking CPOE mostly agree (r = {tc['r'][0]:.2f}); the part only tracking sees is {P(tc['share_gap'][0])} of box-score CPOE.** Box-score CPOE is tracking CPOE plus the gap between the two expected-completion models (tracking minus box score; a residual SD of {f['identity_resid_sd']:.1f} points comes from the two sources counting slightly different throws). The gap carries {P(tc['share_gap'][0])} of the variance in box-score CPOE between quarterbacks (95% interval {P(tc['share_gap'][1])} to {P(tc['share_gap'][2])}), and tracking CPOE {P(tc['share_ngs'][0])}. Separation is only part of that gap: the gap tracks his targets' separation at r = {tc['gap_sep_r'][0]:.2f} ({tc['gap_sep_r'][1]:.2f} to {tc['gap_sep_r'][2]:.2f}) and his tight-window rate at r = {tc['gap_aggr_r']:.2f}; the rest is what tracking sees and play-by-play does not, such as the rush and the quarterback's movement at the throw. On {rb['n']} quarterback-seasons from 2018-2024, before NGS rebuilt its model for 2025, the gap's share is {P(rb['share_gap'])}.
4. **Separation travels with the receiver, not with the quarterback.** A receiver's separation repeats from one season to the next at r = {iv(rv['stayed']['r'])} when he stays ({rv['stayed']['n']} receiver-seasons with {fo['min_receiver_targets']}+ measured targets) and {iv(rv['moved']['r'])} when he changes teams ({rv['moved']['n']}). The separation of a quarterback's targets repeats at {iv(qb['stayed']['r'])} when he stays and {iv(qb['moved']['r'])} when he changes teams ({qb['moved']['n']}). Separation is mostly the receiver's (and his scheme's), so a quarterback should not be charged or credited for it.
5. **Tracking CPOE repeats about as well as box-score CPOE but forecasts next season no better.** Over {f['pairs']} consecutive seasons by the same quarterback, box-score CPOE repeats at r = {iv(rp['cpoe']['yoy'])} and tracking CPOE at {iv(rp['ngs_cpoe']['yoy'])}; the difference, {ivs(f['yoy_diff_ngs_minus_box'], 2)}, is not clear of zero. For next season's EPA per dropback, box-score CPOE correlates at {rp['cpoe']['next_epa'][0]:.2f} and tracking CPOE at {rp['ngs_cpoe']['next_epa'][0]:.2f}. Out of sample (fit on {fc['train_pairs']} pairs starting {f['train']}, tested on {fc['test_pairs']} starting {f['test']}), R² for next season's EPA per dropback is {fc['r2']['cpoe']:.3f} from box-score CPOE and {fc['r2']['ngs_cpoe']:.3f} from tracking CPOE, a difference of {ivs(fc['diff']['ngs_minus_box'])}; box-score CPOE with separation removed, {fc['r2']['cpoe_adj']:.3f}. EPA per dropback alone gives {fc['r2']['epa']:.3f}, and adding either CPOE to it changes little ({fc['r2']['epa_cpoe']:.3f} box score, {fc['r2']['epa_ngs_cpoe']:.3f} tracking; the gain from adding box-score CPOE is {ivs(fc['diff']['epa_cpoe_minus_epa'])}). Adding his targets' separation as well changes it by {ivs(fc['diff']['sep_added'])}.
6. **The {last} board: who box-score CPOE flatters and who it shortchanges.** Among {bl['n']} qualified passers, tracking and box-score CPOE rank them alike (rank r = {bl['rank_r']:.2f}). Measured as tracking minus box-score expected completion, in points over the league, tracking rated the throws easiest against what play-by-play expected for {nm(bl['most_helped'])}, so box-score CPOE flatters them; it rated them hardest for {nm(bl['least_helped'])}, so box-score CPOE undersells them. Separation itself moves no qualified {last} passer's box-score CPOE by more than {bl['max_abs_sep_part']:.1f} points. {cur} through Week {f['through_week']} ({bc['n']} passers): easiest {nm(bc['most_helped'])}; hardest {nm(bc['least_helped'])}. Both boards are in `qb_board_{last}.csv` and `qb_board_{cur}.csv`.

![Two CPOEs](two_cpoe.png)
![By separation](cpoe_by_separation.png)
![Which CPOE](which_cpoe.png)
![Follows](separation_follows.png)

## Method
- **Attempts:** regular-season pass attempts with nflfastR's completion probability, sacks, spikes and two-point tries left out. Box-score CPOE = completions minus the sum of nflfastR's `cp`, per 100 attempts (the mean of `cpoe`).
- **Separation of a quarterback's targets:** each attempt takes its receiver's NGS average separation for that game, when NGS has a weekly row for him (5+ targets); the quarterback-season value is the mean over his measured attempts (median coverage {P(f['qb_sep_cov'][0])}, range {P(f['qb_sep_cov'][1])} to {P(f['qb_sep_cov'][2])}).
- **Tracking CPOE and the gap:** NGS season rows give expected completion and CPOE for qualified passers. Gap = NGS expected completion minus nflfastR expected completion, so box-score CPOE is close to tracking CPOE plus the gap. Every quarterback number is centred on its season's mean before it is compared, so league-wide shifts (including the 2025 rebuild of the NGS model) are not read as player signal.
- **Shares:** the share of box-score CPOE carried by a part = cov(CPOE, part) / var(CPOE); the parts' shares add up to one.
- **Receiver against quarterback:** year-to-year r of separation for receiver-seasons with {fo['min_receiver_targets']}+ measured targets on one team, split by whether the receiver changed teams; the same for the separation of a quarterback's targets, split by whether the quarterback changed teams.
- **Which CPOE to trust:** year-to-year r and the correlation with next season's EPA per dropback (nflfastR `qb_epa`), over consecutive seasons by the same quarterback. The forecast test fits a one- or two-variable linear model on pairs starting {f['train']} and scores R² on pairs starting {f['test']} against the training mean; its intervals resample quarterbacks in both sets and refit on every draw ({f['boot']:,} draws). Separation-removed CPOE subtracts the training seasons' slope of CPOE on separation ({f['adj_slope_train']:.2f} points per yard).

## Limits
- This is tracking-derived, not frame-level: NGS publishes separation as a per-game average for receivers with 5+ targets, so I see a receiver's typical separation that game, not the separation on each throw, and {P(1 - f['sep_coverage'])} of attempts have none. The frame-level version is the next step (below).
- Separation is measured when the ball arrives, so it carries the quarterback's timing and placement as well as the route, and a catch and an incompletion end at different moments. Finding 4 is the check on how much is the receiver's.
- I see only the receiver the quarterback threw to, not the open receivers he passed up, so this cannot grade reads.
- The NGS expected-completion model is the NFL's and is not public; it was introduced for 2018 and rebuilt for 2025. Centring by season handles a level shift, not a change in what the model rewards; the 2018-2024 check in finding 3 is the guard.
- Qualified passers only (NGS season rows), {f['qb_seasons']} quarterback-seasons and {f['pairs']} consecutive pairs; the forecast test has {fc['test_pairs']} test pairs, so its intervals are wide.

## Files
`cpoe_by_separation.csv`, `separation_follows.csv`, `qb_board_{last}.csv`, `qb_board_{cur}.csv`, `findings.json`
"""


def _pam_verdict(f):
    """The title follows the results: does each edge clear zero once the situation is held fixed?"""
    pa, m, run = f["play_action"]["epa"], f["motion"]["pass"]["epa"], f["establish_run"]["run_epa"]["slope"]
    a = "play action adds value" if pa[1] > 0 else "play action's edge is not clear of zero"
    b = "motion by itself does not" if m[1] <= 0 <= m[2] else ("motion adds value too" if m[1] > 0 else "motion costs a little")
    c = "a good run game is not needed" if run[1] <= 0 <= run[2] else ("it works better behind a good run game" if run[1] > 0 else "it works better behind a poor run game")
    return f"{a}, {b}, and {c}"


def _zero(v, up, down, none):
    """The words for an interval: above zero, below zero, or spanning it."""
    return up if v[1] > 0 else down if v[2] < 0 else none


def play_action_motion():
    f = F("19-play-action-motion")
    a, m, d, e, rp, h, tr = f["play_action"], f["motion"], f["diminishing"], f["establish_run"], f["repeat"], f["held_out"], f["trend"]
    cur = f["current_season"]; ss = f["by_season"]; o = a["outcomes"]; bd = f["board"]; ch = d["changes"]
    iv = lambda v, n=3: f"{v[0]:+.{n}f} (95% interval {v[1]:+.{n}f} to {v[2]:+.{n}f})"
    sh = lambda v, n=3: f"{v[0]:+.{n}f} ({v[1]:+.{n}f} to {v[2]:+.{n}f})"
    P = lambda x, n=0: f"{100 * x:.{n}f}%"
    row = lambda rows, b: next(r for r in rows if r["bin"] == b)
    teams = lambda rows: ", ".join(f"{t} ({P(v)})" for t, v in rows)
    rob = f["robustness"]["play_action"]; lo = min(rob, key=lambda r: r["edge"][0]); hi = max(rob, key=lambda r: r["edge"][0])
    nclear = sum(r["edge"][1] > 0 for r in rob)
    keep = a["epa"][0] / a["raw"][0]
    sit = "; ".join(f"{r['bin']} {sh(r['edge'])}" for r in a["by_situation"])
    five = [e[k]["p"] for k in ("run_epa", "run_success", "run_rate", "success_so_far", "runs_so_far")]
    return f"""# 19 Play Action and Motion: {_pam_verdict(f)}

**The question:** every offensive staff is told to fake more and move more, and that the fake only works once the run is established. Are play action and pre-snap motion worth it once the situation is held fixed, do they still pay when a team uses them more, and does play action need a good run game? My bets before running the controlled models: play action keeps most of its raw edge, the edge shrinks with use, it does not need the run, and motion is worth a little on passes and nothing on runs.
**Inspired by:** the public work on whether running well helps the play fake, by Ben Baldwin (Football Outsiders) and Josh Hermsmeyer (FiveThirtyEight). What is new here is the FTN charting: motion as well as play action, every season since {ss[0]['season']}, and a direct test of what happens as use rises.
**Data:** nflverse play-by-play, {f['seasons']} regular seasons ({f['plays']:,} runs and dropbacks; {cur} through Week {f['through_week']}), joined play by play to FTN Data via nflverse (play action, motion, run-pass option and screen flags; every play matched) and to nflverse participation for offensive personnel ({f['seasons'].split('-')[0]}-{f['personnel_through']}; {cur} is not posted). Pulled {f['pulled'][f'ftn_charting_{cur}.parquet']}. FTN's charting is licensed CC-BY-SA 4.0.
**Code:** [`projects/play_action_motion.py`](../../projects/play_action_motion.py). Follows up the play-action next step in [study 06](../06-pass-run/).

## What I found
1. **Play action adds {a['epa'][0]:+.3f} EPA per dropback with the situation held fixed, {P(keep)} of its raw edge.** Dropbacks with a fake averaged {a['epa_with']:+.3f} EPA and those without {a['epa_without']:+.3f}, a raw gap of {sh(a['raw'])} on {a['pa']:,} fakes in {a['n']:,} dropbacks. Part of that is when teams fake and who is throwing; against the same down, distance, field position, score, clock, personnel, quarterback and defense the edge is {iv(a['epa'])}. My bet that it keeps most of the raw edge {'held' if keep > 0.6 else 'mostly failed: about half is the situation' if keep > 0.4 else 'failed'}. It is a bigger-play call, not a safer one: {o['explosive'][0]:+.1f} points of 20-yard plays ({o['explosive'][1]:+.1f} to {o['explosive'][2]:+.1f}), {o['yards'][0]:+.1f} yards a dropback and throws {o['air_yards'][0]:+.1f} yards deeper, but {o['sack'][0]:+.1f} points of sack rate ({o['sack'][1]:+.1f} to {o['sack'][2]:+.1f}) and {o['success'][0]:+.1f} points of success rate ({o['success'][1]:+.1f} to {o['success'][2]:+.1f}). Interceptions: {o['interception'][0]:+.2f} points ({o['interception'][1]:+.2f} to {o['interception'][2]:+.2f}).
2. **The clearest edge is on first down.** By situation: {sit}. Third and fourth down rest on few fakes ({row(a['by_situation'], '3rd/4th and 1-3')['plays']:,} and {row(a['by_situation'], '3rd/4th and 4+')['plays']:,}), so I would not build a plan on those two. From shotgun or pistol the edge is {sh(row(a['by_qb_location'], 'shotgun or pistol')['edge'])} and from under center {sh(row(a['by_qb_location'], 'under center')['edge'])}, and those intervals overlap almost entirely.
3. **Motion by itself {_zero(m['pass']['epa'], 'adds value on passes', 'costs a little on passes', 'adds nothing I can measure on passes')}, and {_zero(m['run']['epa'], 'adds value on runs', 'costs a little on runs', 'nothing on runs')}.** On {m['pass']['n']:,} dropbacks the raw gap is {sh(m['pass']['raw'])}; with the situation, quarterback and defense held fixed it is {iv(m['pass']['epa'])}. On {m['run']['n']:,} designed runs it is {iv(m['run']['epa'])}. The raw edge on passes comes from who uses motion and when. My bet on a small gain on passes {'held' if m['pass']['epa'][1] > 0 else 'failed'}. This is all motion before or at the snap together, because the flag does not separate a shift from a man running at the snap. Play action's edge with motion is {sh(row(a['by_motion'], 'motion')['edge'])} and without it {sh(row(a['by_motion'], 'no motion')['edge'])}.
4. **Teams that fake more {_zero(d['usage']['slope'], 'get more from each fake', 'get less from each fake', 'do not measurably get less from each fake, but the test is loose')}.** Measured by a team's play-action rate in its other games that season, each 10 points of extra use moves the edge by {iv(d['usage']['slope'])}. {'That interval is nearly as wide as the edge itself, so it rules out neither a flat edge nor one that is mostly gone after 10 more points of use. ' if d['usage']['slope'][1] <= 0 <= d['usage']['slope'][2] else ''}The heaviest quarter of users ({d['by_usage'][-1]['label']} of dropbacks) still got {sh(d['by_usage'][-1]['edge'])}. Inside a game the first three fakes were worth {sh(d['by_order'][0]['edge'])}, the next three {sh(d['by_order'][1]['edge'])} and the rest {sh(d['by_order'][2]['edge'])}; the slope per fake already shown is {iv(d['order']['slope'])}, so {_zero(d['order']['slope'], 'the edge grows through the game', 'the edge wears off', 'the drop is suggestive, not established')}. Motion shows the same: {iv(d['motion_usage']['slope'])} per 10 points of use.
5. **Play action {_zero(e['run_epa']['slope'], 'works better behind a good run game', 'works better behind a poor run game', 'does not need a good run game')}.** Each extra 0.05 EPA per designed run in a team's other games (about {0.05 / e['run_epa']['sd_moderator']:.1f} standard deviations) changes the edge by {iv(e['run_epa']['slope'])}; each 5 points of rushing success by {iv(e['run_success']['slope'], 4)}. The worst fifth of run games got {sh(e['by_run_epa'][0]['edge'])} from a fake and the best fifth {sh(e['by_run_epa'][-1]['edge'])}. Inside the game, neither how well the runs have gone so far ({sh(e['success_so_far']['slope'])} per 10 points of success) nor how many there have been ({sh(e['runs_so_far']['slope'])} per five runs) {'moves it measurably' if min(five[3:]) > 0.05 else 'is clearly flat: one of the two clears zero'}. The one hint the other way is run frequency: teams that run 5 points more often get {sh(e['run_rate']['slope'])} more per fake (p = {e['run_rate']['p']:.3f}). It is one of five run-game tests, and with that counted (Bonferroni p = {min(1, 5 * e['run_rate']['p']):.3f}) {'it still stands' if 5 * e['run_rate']['p'] < 0.05 else 'I read it as borderline'}.
6. **Play action's edge {_zero(tr['play_action']['slope'], 'may be growing', 'may be fading', 'shows no clear trend')} since {ss[0]['season']}, and motion's has not followed its use.** By season the play-action edge is {"; ".join(f"{r['season']} {r['pa_edge'][0]:+.3f}" for r in ss)}, a change of {iv(tr['play_action']['slope'])} a season. {cur} alone is {sh(ss[-1]['pa_edge'])}. I looked at this after seeing the seasons, and with {ss[0]['season']} left out the slope is {sh(tr['play_action_2022_out']['slope'])}, so it is a warning, not a finding I would bet on. Motion went from {P(ss[0]['motion_rate'])} of plays to {P(ss[-1]['motion_rate'])} while its edge on passes moved by {sh(tr['motion_pass']['slope'])} a season.
7. **How often a team fakes is a trait; how much it gains from a fake is mostly noise.** Play-action rate repeats from season to season at r = {rp['rate_yoy'][0]:.2f} ({rp['rate_yoy'][1]:.2f} to {rp['rate_yoy'][2]:.2f}) and motion rate at {rp['motion_rate_yoy'][0]:.2f}. A team's own play-action edge repeats at {rp['edge_yoy'][0]:.2f} ({rp['edge_yoy'][1]:.2f} to {rp['edge_yoy'][2]:.2f}), and {rp['edge_split_half'][0]:.2f} between odd and even weeks. The spread of team edges ({rp['edge_sd']:.2f}) is about what sampling noise alone gives ({rp['typical_se']:.2f}). In {cur} the heaviest users are {teams(bd['pa_most'])} and the lightest {teams(bd['pa_least'])}; motion is highest for {teams(bd['motion_most'])} and lowest for {teams(bd['motion_least'])}.

![Edges](edges.png)
![Usage](usage.png)
![Run game](run_game.png)
![Trend](trend.png)

## Method
- **Plays:** regular-season runs and dropbacks (throws, sacks, scrambles) with an EPA value, kneels, spikes and trick plays out. Play action is measured on dropbacks that are not run-pass options ({f['dropped']['rpo_dropbacks']:,}) or screens ({f['dropped']['screens']:,}); motion on all dropbacks and on designed runs separately.
- **{ss[0]['season']} scrambles are out** ({f['dropped']['scrambles_2022']:,} plays). FTN marks {P(f['scramble_pa_2022'])} of them as play action against {P(f['scramble_pa_later'])} from {ss[0]['season'] + 1} on, so the flag was not recorded on scrambles that year.
- **Controls:** down by distance, field position, score, quarter by two-minute window, win probability, home field and personnel grouping, plus an average for every quarterback-season (team-season on runs) and every defense-season. Both the outcome and the call are stripped of these, then compared.
- **Use and run game:** a play's team numbers come from that team's other games in the season, so a play never helps set its own usage or run-game number.
- **Intervals:** standard errors clustered by game for average edges and by franchise (32) for anything that depends on how a team plays.
- **What it is worth:** if the average edge held for the added fakes, 10 more points of play action on {f['value']['dropbacks_per_game']:.0f} dropbacks a game would be {f['value']['points_per_season_per_10pts'][0]:.1f} points a season ({f['value']['points_per_season_per_10pts'][1]:.1f} to {f['value']['points_per_season_per_10pts'][2]:.1f}).

## Limits
- This is observational. Coordinators call the fake when they like the look, and the play-by-play does not show the look. The controls remove what the situation, quarterback and defense explain, not that.
- Year-to-year changes cannot settle it: teams that raised their play-action rate by 10 points gained {sh(ch['pa_rate_vs_dropback_epa']['slope_per_10pts'])} EPA on every dropback, far more than the extra fakes could produce on their own ({0.1 * a['epa'][0]:+.3f}), so the likelier reading is that offenses playing well fake more. For motion rate and offensive EPA the same change is {sh(ch['motion_rate_vs_offense_epa']['slope_per_10pts'])}.
- The motion flag is any motion before or at the snap. Motion at the snap may behave differently and is not separable here.
- {cur} has no personnel data yet, so those plays share one "unknown" grouping; with personnel dropped from every season the edge is {sh(next(r for r in rob if r['version'] == 'personnel not held fixed')['edge'])}.
- The benefit of motion to the quarterback's read of the coverage, or of a fake to later runs, is not credited to those plays.

## Files
`team_seasons.csv`, `robustness.csv`, `findings.json`
"""


def _cc_verdict(f):
    """The title follows the year-1 interval."""
    return _zero(f["effect"]["w17"]["1"], "the new coach adds wins", "the new coach costs wins", "most of the bounce was coming anyway")


def coaching_changes():
    f = F("20-coaching-changes")
    e, rg, raw, p, sp, sg, fr, sd, h = f["effect"], f["regression"], f["raw_change_year1"], f["path"], f["splits"], f["split_gaps"], f["firings"], f["spread"], f["held_out"]
    cur, last = f["current_season"], f["last_full"]
    sh = lambda v, n=2: f"{v[0]:+.{n}f} ({v[1]:+.{n}f} to {v[2]:+.{n}f})"  # noqa: E731
    iv = lambda v, n=2: f"{v[0]:+.{n}f} (95% interval {v[1]:+.{n}f} to {v[2]:+.{n}f})"  # noqa: E731
    P = lambda x, n=0: f"{100 * x:.{n}f}%"  # noqa: E731
    w = e["w17"]
    ft, sc, of, de, nq, sq = (sp[k]["w17"] for k in ("first-time coach", "second-chance coach", "offensive background", "defensive background", "new quarterback too", "same quarterback"))
    gaps = {k: v for k, v in sg.items()}
    clear = [k for k, v in gaps.items() if v[1] > 0 or v[2] < 0]
    g = list(gaps.values())
    a = fr["after"]
    un = "; ".join(f"{r['coach']}, {r['team']} {r['season']} ({r['record']}, scoring worth {r['earned']:.1f} wins)" for r in fr["unluckiest"][:4])
    low = ", ".join(f"{r['team']} ({r['record']}, scoring worth {r['earned']:.1f})" for r in f["unlucky_now"])
    op = f["openings_2027"]
    opn = ("I found no announced head-coaching change for 2027 when I checked on " + f["openings_checked"] + ", so there is no opening to read yet" if not op
           else f"The 2027 openings as of {f['openings_checked']}: " + "; ".join(f"{o['team']} ({o['how']} {o['date']}, [club release]({o['source']}))" for o in op))
    bounce_bet = "held" if f["bounce_share"] > 0.5 and w["1"][1] <= 0 <= w["1"][2] else "failed"
    luck_bet = "held" if fr["luck_over_points"][1] > 0.5 else "held only in part"
    return f"""# 20 Coaching Changes: {_cc_verdict(f)}

**The question:** about {f['changes_per_year']:.0f} clubs change head coaches every year, and {P(f['improved_share'])} of them win more the next season. Did the coach do that, or do bad teams bounce back whoever is in charge? And when a club fires its coach, was the team bad or unlucky? My bets before running the matched comparison: most of the first-year gain is the bounce, the part left for the coach is too small to tell from zero, first-time and second-chance hires do about the same, and clubs fire for bad luck nearly as readily as for bad play.
**Inspired by:** the coaching carousel, and my own [Luck Index](../04-luck-index/), which showed that wins beyond what the scoring supports do not carry over. What is new here is the decision built on them: every change since {f['first_hire']} set against teams with the same record that kept their coach.
**Data:** nflverse schedules (opening-day coach, starting quarterback, scores) and play-by-play (EPA), pulled {f['pulled']}: {f['changes']} head-coaching changes from {f['first_hire']} to {f['last_hire']}, of which the {f['changes_scored']} through {last} have a finished first season. The {cur} class is shown separately, through Week {f['through_week']}. How each coach left and each hire's background are my own coding from public biographies; the 2026 exits were checked against NFL.com's coaching tracker. Every row is in `hires.csv`.
**Code:** [`projects/coaching_changes.py`](../../projects/coaching_changes.py)

## What I found
1. **Teams with a new coach gain {raw['w17'][0]:.1f} wins in year 1, and matched teams that kept theirs gain about the same.** The raw gain is {iv(raw['w17'])} wins per 17 games. Set against teams with the same record and point margin that changed nothing, what is left for the new coach is {iv(w['1'])} wins, {sh(e['pd']['1'])} points a game and {sh(e['epa']['1'], 3)} net EPA per play. Following the {p['n']} hires with three finished seasons, the matched teams' bounce is {P(f['bounce_share'])} of the new coaches' ({p['kept'][1]:.1f} to {p['kept'][2]:.1f} wins against {p['changed'][1]:.1f} to {p['changed'][2]:.1f}). My first two bets {bounce_bet}.
2. **Years 2 and 3 {'do not change that' if all(w[k][1] <= 0 <= w[k][2] for k in '23') else 'do change that'}.** The effect is {sh(w['2'])} wins in year 2 and {sh(w['3'])} in year 3, counting the team's results whoever is coaching by then. {P(f['still_there']['2']['share'])} of hires open a second season and {P(f['still_there']['3']['share'])} a third. This rules out a large average effect, not a small one: with {f['changes_scored']} changes I would reliably see about {f['smallest_detectable_wins']:.1f} wins a year or more.
3. **No kind of hire {'clearly beats another' if not clear else 'but one pair separates: ' + clear[0]}.** First-time coaches are at {sh(ft)} wins in year 1 and second-chance coaches at {sh(sc)}; the gap is {sh(g[0])}. Coaches from offense are at {sh(of)} and from defense {sh(de)}, a gap of {sh(g[1])}. The widest gap is the quarterback: with the same passer back {sh(sq)}, with a new one {sh(nq)}, each against matched teams that also kept or changed theirs. That gap, {sh(g[2])}, {'does not clear zero' if g[2][1] <= 0 <= g[2][2] else 'clears zero'}, and clubs with a passer worth keeping were in better shape to begin with.
4. **A change {_zero(sd['difference'], 'is a wider gamble', 'is a narrower gamble', 'is not measurably a wider gamble either')}.** Year-1 results scatter around what the old record predicts by {sd['sd_changed']:.1f} wins for teams with a new coach and {sd['sd_kept']:.1f} for teams that kept theirs (difference {sh(sd['difference'])}). If some hires were large gains and others large losses, the first number would be well above the second. There is some carry-over: a hire's year-1 gap to matched teams correlates with his year-2 gap at r = {f['year1_vs_year2'][0]:.2f} ({f['year1_vs_year2'][1]:.2f} to {f['year1_vs_year2'][2]:.2f}), which could be the roster as much as the coach.
5. **Clubs fire for bad luck {'about as readily as' if fr['luck_over_points'][1] <= 1 <= fr['luck_over_points'][2] else 'less readily than'} for bad play.** Each win the scoring says a team earned lowers the chance of a firing by {-100 * fr['per_points_win'][0]:.1f} points ({-100 * fr['per_points_win'][2]:.1f} to {-100 * fr['per_points_win'][1]:.1f}). Each win of luck on top of that, which study 04 found does not carry over, lowers it by {-100 * fr['per_luck_win'][0]:.1f} ({-100 * fr['per_luck_win'][2]:.1f} to {-100 * fr['per_luck_win'][1]:.1f}): {P(fr['luck_over_points'][0])} of the weight ({P(fr['luck_over_points'][1])} to {P(fr['luck_over_points'][2])}). My bet {luck_bet}. Teams two or more wins unlucky fired their coach {P(fr['rate_unlucky'])} of the time, the rest {P(fr['rate_rest'])}.
6. **{fr['unlucky']} of {fr['n']} firings ({P(fr['unlucky_share'])}) followed a record at least two wins worse than the scoring, and {fr['positive_margin']} came after a season of outscoring opponents.** The unluckiest: {un}. Unlucky teams that fired the coach improved by {a['fired_gain']:.1f} wins ({a['fired_n']} teams) and unlucky teams that kept him by {a['kept_gain']:.1f} ({a['kept_n']}), but the fired group had fallen further; matched, the firing is worth {sh(a['effect'])}.
7. **The {cur} class is {abs(f['class_over_mean']):.1f} wins {'behind' if f['class_over_mean'] < 0 else 'ahead of'} the bounce on average, through Week {f['through_week']}.** Expected is what teams with last year's record, margin and EPA won the next year when they kept their coach. One season of one team misses that number by about three wins either way, so read the table as a record of results, not a grade.
8. **Before the 2027 cycle: the teams whose record is furthest below their scoring.** {low}. {opn}. `teams_{cur}.csv` has every team's record, earned wins and how often a record like it has led to a firing since {f['first_hire'] - 1}.

![Bounce](bounce.png)
![Splits](splits.png)
![Firings](firings.png)

## Method
- **A change:** the coach for the season opener differs from the coach who opened the season before. An interim counts only if he opens the next season. New Orleans 2012 and 2013 are left out: Sean Payton was suspended, not replaced. Moves of franchise (Oakland, San Diego, St. Louis) are one club throughout.
- **The match:** every change against all team-seasons, any year, within {f['match_wins']} wins per 17 games and {f['match_pd']:.0f} points a game that kept their coach (a median of {f['controls_per_change']:.0f} per change; {f['matched']} of {f['changes_scored']} changes matched). The small gap left in record, margin and EPA is removed with a line fit on the teams that kept their coach.
- **Intervals:** {f['boot']:,} resamples of whole franchises, redoing the match and the line each time.
- **Luck:** wins minus Pythagorean wins (exponent 2.37), as in study 04. The firing model is a straight line of fired or not on earned wins and luck; coaches who left by choice ({fr['left_by_choice']}) are out of it.
- **Firings** include contracts not renewed and partings called mutual. Resignations, retirements and moves to another job are not firings.

## Limits
- Matching removes what the record, margin and EPA show. It cannot see what the owner saw: a locker room, an aging roster, a quarterback about to leave. If clubs change coaches when they privately expect worse, the true effect is higher than mine.
- The match is not perfect on history. Teams that changed coaches had been better the year before the bad year ({sh(f['before']['pd'])} points a game against matched teams), so they had more to bounce back to; holding that year fixed too moves the effect to {sh(next(r for r in f['robustness'] if r['version'].startswith('year before'))['effect'])} wins.
- A coaching change usually comes with new coordinators, a new roster and often a new general manager. This measures the whole package against standing still.
- When a coach is fired in season, the interim's games are part of the last year's record. The schedule file misses a few interims, which is why I read only the opening-day coach.
- Points-based wins never reach 0 or 17, so the very worst teams look a little unlucky by construction.
- An average near zero does not say that no coach matters. It says that changing one, as clubs have done it, has not beaten waiting.

## Files
`hires.csv`, `teams_{cur}.csv`, `robustness.csv`, `findings.json`
"""


REPORTS = [("01-flag-audit", flag_audit), ("02-fourth-down-bot", fourth), ("03-sack-leverage", sacks),
           ("04-luck-index", luck), ("05-kickoff-value", kickoff), ("06-pass-run", passrun), ("07-box-score-tax", box_score_tax), ("08-yac-tax", yac_tax),
           ("09-run-game-value", run_game_value), ("10-draft-value", draft_value), ("11-turnovers-forced", turnovers_forced),
           ("12-backup-qb-value", backup_qb_value), ("13-metric-stability-atlas", stability_atlas),
           ("14-explosive-plays", explosive_plays),
           ("15-third-down-luck", third_down_luck),
           ("16-two-point-decisions", two_point),
           ("17-short-yardage", short_yardage),
           ("18-separation-cpoe", separation_cpoe),
           ("19-play-action-motion", play_action_motion),
           ("20-coaching-changes", coaching_changes)]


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


def _rush_leaders(rows):
    """The pass-rush sentence. Players level on plays share the lead; sacks only order the chart."""
    who = lambda rs: " and ".join(f"{r['name']} ({r['team']})" for r in rs)  # noqa: E731
    top = [r for r in rows if r["events"] == rows[0]["events"]]
    if len(top) > 1:
        return f"{who(top)} lead with a sack or QB hit on {top[0]['events']} plays each."
    nxt = [r for r in rows if r["events"] == rows[1]["events"]]
    return f"{who(top)} has a sack or QB hit on {top[0]['events']} plays, ahead of {who(nxt)} with {nxt[0]['events']}{' each' if len(nxt) > 1 else ''}."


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
11. **Pass Rush Leaders** ([chart](pass_rush_leaders.png)). {_rush_leaders(p11['top5'])} [Study 07](../07-box-score-tax/) showed hits and pressures predict future sacks better than sacks do, which is why this counts both.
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


def _odds(p):
    """Simulated odds as text: a simulation never proves 0% or 100%."""
    return "<1%" if p < 0.01 else ">99%" if p > 0.99 else f"{100 * p:.0f}%"


def odds_stage(od):
    w, last = od["week"], od["last_week"]
    return f"through Week {w}" if w <= last else "after the " + ["wild card round", "divisional round", "conference championships", "Super Bowl"][w - last - 1]


def _edge(x):
    """What a Brier gap (negative = my odds closer) and its 95% interval support."""
    v, lo, hi = x
    word = "clearly better" if hi < 0 else "clearly worse" if lo > 0 else "not clearly different"
    return f"{word} ({v:+.4f}, 95% interval {lo:+.4f} to {hi:+.4f})"


def odds_finding(f):
    """The playoff-odds sentences of the weekly database page, read from findings.json whatever the season's stage."""
    od = f["playoff_odds"]
    t, c = od["teams"], od["check"]
    b = c["brier"]["playoff"]
    name = lambda x: f"{x['team']} ({_odds(x['super_bowl'])})"  # noqa: E731
    out = f"**Playoff odds, {odds_stage(od)}.** "
    if od["week"] > od["last_week"] + 3:
        out += f"{t[0]['team']} won the Super Bowl. "
    else:
        out += f"Super Bowl favorites: {', '.join(name(x) for x in t[:4])}. "
    if od["week"] < od["last_week"]:
        live = sorted((x for x in t if 0.05 <= x["playoff"] <= 0.95), key=lambda x: -x["playoff"])
        inn = [x for x in t if x["playoff"] > 0.95]
        out += f"{len(inn)} teams are above 95% to make the playoffs"
        out += f"; still open: {', '.join(x['team'] + ' ' + _odds(x['playoff']) for x in live)}. " if live else ". "
        mv = [f"{x['team']} {_odds(x['before'])} to {_odds(x['now'])}" for x in (od["risers"][:1] + od["fallers"][:1])]
        if mv:
            out += f"Biggest moves on the week: {' and '.join(mv)}. "
    out += (f"The check on {c['seasons'][0]}-{c['seasons'][1]} ({c['team_weeks']:,} team-weeks, constants fit on the other seasons): a Brier score of {b['model']:.3f} for making the playoffs, "
            f"against {b['even']:.3f} for calling everything 50/50 and {b['record']:.3f} for the same simulation run on win-loss records alone. Against records the EPA ratings are {_edge(b['vs_record'])}. "
            f"([odds](playoff_odds.png), [check](odds_check.png))")
    return out


def odds_section(f):
    od = f["playoff_odds"]
    c, r, tb = od["check"], od["rating"], od["tiebreakers"]
    lab = {"playoff": "Make the playoffs", "division": "Win the division", "bye": "Earn the bye", "super_bowl": "Win the Super Bowl"}
    rows = "\n".join(f"| {lab[k]} | {b['model']:.4f} | {b['record']:.4f} | {b['base']:.4f} | {b['even']:.4f} | {b['vs_record'][0]:+.4f} ({b['vs_record'][1]:+.4f} to {b['vs_record'][2]:+.4f}) | {b['vs_base'][0]:+.4f} ({b['vs_base'][1]:+.4f} to {b['vs_base'][2]:+.4f}) |"
                     for k, b in c["brier"].items())
    wk = "\n".join(f"| {x['weeks'][0]}-{x['weeks'][1]} | {x['n']:,} | {x['model']:.3f} | {x['record']:.3f} |" for x in c["by_week"])
    n = c["next_game"]
    unclear = [lab[k].lower() for k, b in c["brier"].items() if b["vs_record"][1] < 0 < b["vs_record"][2]]
    say = "none of the four gaps over records alone is clear of zero" if len(unclear) == 4 else ("every gap over records alone is clear of zero" if not unclear else f"the gap over records alone is not clear of zero for: {', '.join(unclear)}")
    sb = c["brier"]["super_bowl"]["vs_base"]
    sb_say = "" if sb[2] < 0 else " For the Super Bowl the odds are not clearly better than giving every team 1 in 32."
    return f"""## Do the playoff odds hold up?

I ran the same code after every week of {c['seasons'][0]}-{c['seasons'][1]}, each season with constants fit on the other three, and scored the odds against what happened. Brier score is the average squared miss, so lower is better.

| Odds to | EPA ratings | Records only | Base rate | 50/50 | EPA minus records (95% interval) | EPA minus base rate (95% interval) |
|---|---|---|---|---|---|---|
{rows}

| After weeks | Team-weeks | EPA ratings, playoffs | Records only, playoffs |
|---|---|---|---|
{wk}

- **They mean what they say.** Grouped by tenths, the playoff odds miss the real rate by {100 * c['calibration_gap']:.1f} points on average ([chart](odds_check.png)).
- **Most of the information is in the standings.** On this sample {say}. "Records only" is the same simulator with regressed win percentage as the rating, so it also knows the schedule and the tiebreakers.{sb_say}
- **One game at a time,** the EPA rating misses next week's margin by {n['mae_model']:.2f} points on average over {n['games']:,} games, records by {n['mae_record']:.2f}, and the point spread by {n['mae_spread']:.2f}. The market knows about injuries and matchups; these ratings do not.
- The intervals resample the {c['blocks']} conference-seasons, because the clubs in one race rise and fall together. Eight is few, so read them as rough.

How the odds are built:

- **Data.** The team rows on this page and the nflverse schedule and results, pulled {od['schedule_pulled']}.
- **Rating.** Season-to-date EPA per play on offense and defense against the league, each shrunk by its own odd-even reliability (offense r = {r['r'][0]:.2f}, half signal after {r['k'][0]:.1f} games; defense r = {r['r'][1]:.2f}, {r['k'][1]:.1f} games). Regressing the next week's margin on the rating gap gives {r['points_per_unit']:.1f} points per 1.0 of EPA per play and {r['home_field']:.1f} points for home field ({r['games']:,} games, 2022-25).
- **Simulation.** {od['sims']:,} finishes after each completed week. Each one draws every team's true strength around its rating, then plays the remaining games with {r['game_noise']:.1f} points of game-to-game noise.
- **Tiebreakers.** The [NFL's procedures](https://www.nfl.com/standings/tie-breaking-procedures) (read Dec. 30, 2026) for divisions, wild cards and seeds, restarting when a step drops a club. The last two steps, net touchdowns and the coin toss, are drawn at random. Run on the real results of {tb['seasons'][0]}-{tb['seasons'][1]}, the code gives the wild-card games and byes that were played in {tb['matched']} of {tb['n']} seasons.
- **Playoffs.** Reseeded after the wild card round, higher seed at home, Super Bowl on neutral ground. Once a round is final its results are fixed and the next refresh adds a row for it, so after Week 18 these become bracket odds.
- ">99%" and "<1%" are simulation results, not clinching math.

"""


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

Every game of the season as rows: one per team per game and one per player per game, rebuilt on every weekly refresh, with five views a staff would pull on a Monday and playoff odds for every team. Before ranking anyone I test which of these weekly numbers carry over, on {rp['team_seasons']} team-seasons from 2022-25. Through **{w} of {f['season']}** (regular season, completed weeks only; {f['plays']:,} plays).

| | |
|---|---|
| <img src="what_repeats.png" width="100%"> | <img src="recent_form.png" width="100%"> |
| <img src="explosive_plays.png" width="100%"> | <img src="third_down_oe.png" width="100%"> |
| <img src="red_zone_td.png" width="100%"> | <img src="playoff_odds.png" width="100%"> |
| <img src="odds_check.png" width="100%"> | |

## What I found

1. **Efficiency and style repeat; red-zone touchdown rate and turnover margin barely do.** Split by odd and even weeks of the same team-season, offensive EPA per play ({fmt_r('off_epa')}) and early-down pass rate over expected ({fmt_r('neutral_proe')}) hold up, and so does the offense's explosive-play rate ({fmt_r('off_explosive')}). Red-zone touchdown rate ({fmt_r('rz_td_rate')}) and turnover margin ({fmt_r('turnover_margin_pg')}) are close to noise inside a season. Defense repeats less than offense ({fmt_r('def_epa')}). ([chart](what_repeats.png))
2. **The season to date predicts the next month better than the last four weeks do.** Across every cut from Week {ft['cuts'][0]} to Week {ft['cuts'][1]} of 2022-25 ({ft['pairs']:,} team-cuts), net EPA per play over the season so far correlates r = {ft['r_season_to_date']:.2f} with the next four weeks; the last four weeks alone give r = {ft['r_last4']:.2f} (gap {gap[0]:+.2f}, 95% interval {gap[1]:+.2f} to {gap[2]:+.2f}). Fit on 2022-23, {blend}; on 2024-25 the season-to-date number gives r = {ft['test_r_season_to_date']:.2f} against {ft['test_r_last4']:.2f} for the last four weeks. Hot and cold streaks are worth a look, not a re-rating.
3. **Recent form in 2026 ({lw}).** Biggest rise over the season-to-date line: {", ".join(f"{x['team']} ({x['change']:+.3f})" for x in fm['hottest'])}. Biggest drop: {", ".join(f"{x['team']} ({x['change']:+.3f})" for x in fm['coldest'])}. By finding 2, read these as questions for the film, not as the new level. ([chart](recent_form.png))
4. **Explosive plays.** {ex['top5_off'][0]['team']} leads with {pct(ex['top5_off'][0]['off_explosive'], 1)} of plays going for {EXPLOSIVE_PASS}+ yards through the air or {EXPLOSIVE_RUN}+ on the ground, then {ex['top5_off'][1]['team']} ({pct(ex['top5_off'][1]['off_explosive'], 1)}) and {ex['top5_off'][2]['team']} ({pct(ex['top5_off'][2]['off_explosive'], 1)}); the league rate is {pct(ex['league_off'], 1)}. {ex['top5_def'][0]['team']} allows the fewest ({pct(ex['top5_def'][0]['def_explosive'], 1)}). Explosive rate tracks offensive EPA closely this year (r = {ex['corr_with_off_epa']:.2f}). The most explosive players: {", ".join(f"{x['player']} ({x['team']}, {x['explosive']})" for x in xp[:3])}. ([chart](explosive_plays.png))
5. **Third downs over expected.** Expected conversions come from yards to go alone ({pct(td['expected_by_ytg']['1'])} at 3rd-and-1, {pct(td['expected_by_ytg']['5'])} at 3rd-and-5, {pct(td['expected_by_ytg']['10'])} at 3rd-and-10, fit on {td['model_third_downs']:,} third downs from 2022-25). Best: {", ".join(t3(x) for x in td['top5'][:3])}. Worst: {", ".join(t3(x) for x in td['bottom3'])}. It repeats only weakly ({fmt_r('third_oe')}), so a team well above expected is more likely to drift back than to stay. ([chart](third_down_oe.png))
6. **Red-zone touchdown rate.** The league turns {pct(rz['league'])} of {rz['trips']:,} trips into touchdowns. Best: {", ".join(rzt(x) for x in rz['top5'][:3])}. Worst: {", ".join(rzt(x) for x in rz['bottom3'])}. With almost no repeatability inside a season (finding 1), the ends of this list are where I would expect the most regression. ([chart](red_zone_td.png))
7. {odds_finding(f)}

## The tables

| File | Rows | One row per | Holds |
|---|---|---|---|
| [`team_week.csv`](team_week.csv) | {f['rows']['team_week']:,} | team per game, regular seasons {f['rows']['seasons'][0]}-{f['rows']['seasons'][1]} | points for and against; plays, EPA and success; dropbacks; explosive plays (pass and run); turnovers; sacks taken; neutral early-down plays and pass over expected; third-down attempts, conversions and expected conversions; red-zone trips and touchdowns; the same columns for the defense with a `def_` prefix |
| [`player_week.csv`](player_week.csv) | {f['rows']['player_week']:,} | player per game, {f['season']} | passing (dropbacks, attempts, completions, yards, TD, INT, sacks, EPA, CPOE), rushing (carries, yards, TD, EPA, successes, 10+ yard runs) and receiving (targets, catches, yards, TD, air yards, EPA, 20+ yard catches) |
| [`playoff_odds.csv`](playoff_odds.csv) | {f['rows']['playoff_odds']:,} | team per completed week, {f['season']} | record, rating in points, expected wins, and the odds of the playoffs, the division, the bye and the Super Bowl; weeks after {f['playoff_odds']['last_week']} are playoff rounds |
| [`playoff_odds_backtest.csv`](playoff_odds_backtest.csv) | {f['rows']['playoff_odds_backtest']:,} | team per week, {f['playoff_odds']['check']['seasons'][0]}-{f['playoff_odds']['check']['seasons'][1]} | the odds I would have given, the records-only odds (`record_`), and what happened (`y_`) |

Every rate on this page is a sum of these columns divided by another, so any split (home and away, a date range, a division) is one query away. [`sql/05_weekly_form.sql`](../../sql/05_weekly_form.sql) builds the season and last-four-week table straight from `team_week.csv` with DuckDB, and [`sql/06_playoff_odds.sql`](../../sql/06_playoff_odds.sql) lists the current odds with the change from a week earlier.

{odds_section(f)}## Method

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
- The playoff odds use team EPA only: no injuries, no quarterback changes, no opponent adjustment, no preseason expectation, and no sense that a team with its seed locked may rest starters in Week 18.
- Player rows are play-by-play credits: the passer on dropbacks, the rusher on runs, the targeted receiver on throws. Blocking and coverage are not in them.

## Reproduce

```bash
python -m projects.weekly_db --refresh   # re-downloads the season in progress
```

Code: [`projects/weekly_db.py`](../../projects/weekly_db.py) and [`projects/playoff_odds.py`](../../projects/playoff_odds.py). Numbers: [`findings.json`](findings.json).
"""


def weekly_section():
    if not (R / WDB / "findings.json").exists():
        return ""
    f = F(WDB)
    ft, r = f["form_test"], f["repeatability"]["r"]
    od = f["playoff_odds"]
    figs = ["playoff_odds", "what_repeats", "recent_form"]
    cells = "".join(f'<td width="33%"><a href="reports/{WDB}/"><img src="reports/{WDB}/{x}.png" width="100%"></a></td>' for x in figs)
    return (f"\n## 2026 weekly database\n\nEvery 2026 game as rows ({f['rows']['team_week']:,} team-games since 2022 and {f['rows']['player_week']:,} player-games this season), "
            f"rebuilt every week through Weeks {f['weeks'][0]}-{f['weeks'][1]}, with explosive plays, red-zone touchdown rate, third downs over expected and recent form. "
            f"First I test what repeats: offensive EPA per play splits at r = {r['off_epa'][0]:.2f} between halves of a season, red-zone touchdown rate at r = {r['rz_td_rate'][0]:.2f}, "
            f"and the season to date predicts the next four weeks better than the last four do (r = {ft['r_season_to_date']:.2f} vs {ft['r_last4']:.2f}). "
            f"Playoff odds for every team come from {od['sims']:,} simulated finishes a week, checked on 2022-25. "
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

**Try the player evaluation board:** I also built a [player evaluation app](https://github.com/IForSureI/nfl-player-eval) in C#, React and SQL Server on the same nflverse data, with player files, position boards, 2026 projections and draft boards. [Open the live demo](https://iforsurei.github.io/nfl-player-eval/), no sign-in needed.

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
| Offensive staff, pro personnel and pro scouting | Are explosive plays a skill a team keeps, what is one worth, and should they change a forecast? | [14 Explosive Plays](reports/14-explosive-plays/) |
| Pro scouting, self-scout and front office | Is a team's third-down and red-zone success a trait or a streak, and how much of it will last? | [15 Third Downs and the Red Zone](reports/15-third-down-luck/) |
| Head coach and offensive staff | Is a quarterback sneak worth calling on 3rd and 4th and short, and how does it move the fourth-down chart? | [17 Short Yardage](reports/17-short-yardage/) |
| Quarterback evaluation, pro scouting and the draft room | How much of a quarterback's CPOE is his receivers getting open, and should we judge him on the box-score or the tracking version? | [18 Separation and CPOE](reports/18-separation-cpoe/) |
| Offensive coordinator and self-scout | Should we fake and move more, and do we need to run well first? | [19 Play Action and Motion](reports/19-play-action-motion/) |
| Ownership and front office | Will a new head coach make us better, or is the bounce coming anyway? | [20 Coaching Changes](reports/20-coaching-changes/) |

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
