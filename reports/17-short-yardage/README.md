<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 16 Two-Point Decisions](../16-two-point-decisions/) &nbsp;|&nbsp; [18 Separation and CPOE →](../18-separation-cpoe/)</sub>

# 17 Short Yardage
### The sneak beats every other short-yardage play, but the Eagles' sneak is not measurably better than other teams' (my bet on an Eagles edge failed); their edge was calling it more

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2018-2026](https://img.shields.io/badge/seasons-2018--2026-1d2433) ![method: play-by-play](https://img.shields.io/badge/method-play--by--play-c2410c) ![method: standardized logit](https://img.shields.io/badge/method-standardized%20logit-c2410c) ![method: game bootstrap](https://img.shields.io/badge/method-game%20bootstrap-c2410c) ![method: permutation test](https://img.shields.io/badge/method-permutation%20test-c2410c) ![method: win probability](https://img.shields.io/badge/method-win%20probability-c2410c) ![method: hypothesis failed](https://img.shields.io/badge/method-hypothesis%20failed-c2410c)

**TL;DR**

- On 3rd and 4th down with 1-2 yards to go, a quarterback sneak converts 82% in the same situations where a non-QB run converts 66% and a pass 59%: an edge of +16.6 points over the run (95% interval +14.6 to +18.8), 1,666 sneaks, 2018-2026.
- The Eagles' sneak converts 85.8% since 2022 against 82.8% for other teams' sneaks, +0.8 points adjusted (95% interval -8.9 to +9.0, permutation p = 0.46): my bet on an Eagles edge failed, and team sneak rates show no sign of repeating year to year (r = -0.06, 95% interval -0.43 to +0.27).
- Their edge was volume: a sneak on most of their 3rd/4th-and-1 plays, 1.22 a game, which at the league sneak's edge is worth 0.23 wins (95% interval 0.20 to 0.26) and 11 points a season. The push sneak is legal in 2026 (a 2025 ban failed 22-10, 24 needed; no 2026 proposal; checked 2026-12-08).

<p align="center"><img src="conversion_by_play_type.png" width="720" alt="Conversion on 3rd and 4th down with 1 and 2 yards to go, by play type, with 95% intervals."></p>
<p align="center"><sub>Conversion on 3rd and 4th down with 1 and 2 yards to go, by play type, with 95% intervals.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Converted, same situations: sneak / non-QB run / pass | **82.2% / 65.6% / 59.5%** |
| Sneak minus non-QB run (95% interval) | **+16.6 pts (+14.6 to +18.8)** |
| Sneak minus non-QB run, 4th down / goal line | **+12.4 / +13.0 pts** |
| Eagles' sneaks since 2022: converted | **97 of 113 (85.8%)** |
| Eagles minus other teams' sneaks, adjusted (95% interval) | **+0.8 pts (-8.9 to +9.0); p = 0.46** |
| Team sneak rate, year-to-year r | **-0.06 (-0.43 to +0.27)** |
| A conversion is worth: 3rd down / 4th down (expected points) | **2.3 / 4.7** |
| Sneak edge at the Eagles' volume: wins / points a season | **0.23 / 11** |
| 4th-and-1 break-even at midfield: win probability / expected points | **77% / 42%** |

## Why it matters for a club

- **Head coach and game management:** the fourth-down chart should carry the team's own short-yardage play. With a sneak converting far more often than a handoff on 4th and 1, going is right almost anywhere on expected points; the chart is only as good as the conversion chance it is given.
- **Offensive staff and offensive line personnel:** the sneak's edge comes from the play, not from one team, so the question for a staff is whether its quarterback, center and guards can run it often, not whether they can run it better than the Eagles. Interior line mass and the quarterback's comfort under center are what to weigh.
- **Pro scouting and advance scouting:** an opponent's sneak rate on 3rd and 1 is a tendency worth a defensive call; its conversion rate on a season of sneaks is mostly noise, so the scouting report should not sell a team's sneak as unstoppable on one year's numbers.
- **League and rules:** the play narrowly survived a 2025 vote and drew no 2026 proposal; a club that leans on it should plan for the rule changing, and this page prices what that would cost.

## The question

**What is a quarterback sneak worth on 3rd and 4th and short, and is the Eagles' push sneak better than everyone else's?**

The Eagles made the quarterback push sneak (the "tush push") famous, and the league spent two offseasons arguing about banning it. What is a quarterback sneak worth? On 3rd and 4th down with 1 or 2 yards to go, does it convert more often than a handoff or a pass once the situation is held fixed; how much better is the Eagles' version than everyone else's; and what is the difference worth in points, wins and fourth-down decisions? My hypothesis going in had two parts: the sneak is the best short-yardage play, and the Eagles' push sneak is a repeatable edge over other teams' sneaks. The first held; the second failed.

**Inspired by:** the public argument over the play, from the Packers' 2025 proposal to ban it to its survival in 2026; the fourth-down method is [study 02](../02-fourth-down-bot/).  

## Data

nflverse play-by-play 2018-2026 (16,603 third and fourth downs with 1-2 yards to go in 2,462 games; 2026 through Week 16), the nflverse players table (positions), and for the go/kick line the win-probability and kick models of [study 02](../02-fourth-down-bot/), refit here with the same code on 2006-2025 (win probability) and 2016-2026 (conversion, field goals, punts). Rule status and roster news checked 2026-12-08.

## Results

### 1. A sneak converts 82% of the time in the same situations where a non-QB run converts 66% and a pass 59%.

Holding distance, field position, down, the pregame spread and season fixed (a logit, every play then scored as each play type), the sneak beats a non-QB run by +16.6 points (95% interval +14.6 to +18.8), a pass by +22.7 points (95% interval +20.5 to +25.4) and other quarterback designed runs by +11.8 points (95% interval +7.8 to +16.4). Intervals resample whole games (300 draws). Raw, on 1 yard to go: sneaks 84.3% of 1,622 (95% interval 82.4% to 86.0%), non-QB runs 69.3% of 5,544, passes 59.3% of 2,705. In `robustness_sneak_edge.csv` I refit the edge on sneaks and non-QB runs only (the main version there is +15.4 points on 9,053 plays, against +16.6 on all 16,603 plays above); the edge holds in all 8 other versions (+13.0 to +17.8 points; the Eagles left out, 2022-2026 only, strict up-the-middle sneaks, goal line left out, botched under-center snaps counted as failed sneaks, and others), and 9 of 9 intervals are above zero.

### 2. It holds on 4th down and at the goal line; at 2 yards there are too few sneaks to say.

On 4th down the sneak beats a non-QB run by +12.4 points (95% interval +8.3 to +16.6) (574 sneaks); at the 1- or 2-yard line by +13.0 points (95% interval +3.8 to +20.4) (141 sneaks), where everything converts less. On 2 yards to go teams called only 44 sneaks in 2018-2026, and the edge there is +7.3 points (95% interval -4.8 to +20.4): not distinguishable from zero.

### 3. The Eagles called a sneak on 57% to 67% of their 3rd- and 4th-and-1 plays from 2022 to 2025; the rest of the league, 16% to 17%.

That is 1.1 to 1.6 sneaks a game against 0.33 to 0.37 for the average other team. Before 2022 the Eagles' share was 22% to 42%. The league's share has crept up, to 20% in 2026, with 7 teams at 10 or more sneaks so far. The Eagles have 4 sneaks in 2026 (21% of 3rd/4th-and-1 plays): Jalen Hurts went on injured reserve on Oct. 17, 2026 with blood clots and is out for the season; the Eagles started Tanner McKee in Weeks 6-8 and Joe Milton from Week 9 (news checked 2026-12-08).

<p align="center"><img src="usage_by_season.png" width="720" alt="Share of 3rd- and 4th-and-1 plays that were quarterback sneaks, the Eagles and the rest of the league, by season."></p>
<p align="center"><sub>Share of 3rd- and 4th-and-1 plays that were quarterback sneaks, the Eagles and the rest of the league, by season.</sub></p>

### 4. The Eagles' sneak converts about as often as other teams' sneaks; the gap is not beyond chance.

From 2022 to 2026 the Eagles converted 97 of 113 sneaks, 85.8% (95% interval 78.2% to 91.1%), and other teams 82.8% of 998 (80.3% to 85.0%). The raw gap is +3.1 points (95% interval -5.1 to +10.1); holding distance, field position, down, spread and season fixed it is +0.8 points (95% interval -8.9 to +9.0). Shuffling the Eagles label within season and distance (5,000 shuffles) gives a gap this large 46% of the time (p = 0.46). Over 2018-2026 it is +1.8 points (95% interval -5.5 to +7.5), p = 0.39. Across the 29 teams with 10+ sneaks since 2022, sneak rates spread no more than binomial chance would spread them (chi-square 32.9 on 28 degrees of freedom, p = 0.24), and after shrinking each team toward the league the Eagles rank 6 of 32. A team's sneak rate shows no sign of repeating: year to year r = -0.06 (95% interval -0.43 to +0.27; 35 team-season pairs with 8+ sneaks), odd weeks against even weeks r = +0.20 (24 teams). By the stability rule I hold every study to, a team's sneak rate is not a skill I can measure yet, so I do not rank or price it. What the Eagles had that others did not was the willingness to call it (113 sneaks since 2022; next most, BUF with 97).

<p align="center"><img src="eagles_vs_league.png" width="720" alt="Sneak conversion rate by season, the Eagles and the rest of the league, with 95% intervals."></p>
<p align="center"><sub>Sneak conversion rate by season, the Eagles and the rest of the league, with 95% intervals.</sub></p>

<p align="center"><img src="team_funnel.png" width="720" alt="Every team's sneaks since 2022 against the range a league-average team would land in by chance."></p>
<p align="center"><sub>Every team's sneaks since 2022 against the range a league-average team would land in by chance.</sub></p>

### 5. The sneak is worth about 0.23 wins a season at the Eagles' volume, almost all of it from the play, not from the Eagles.

A conversion on these downs is worth 2.3 expected points on 3rd down and 4.7 on 4th (nflfastR's EP model: average EPA of a converted play minus a failed one), and 4.6 and 11.4 win-probability points (study 02's win-probability model: first down past the sticks against the next state). On the Eagles' own 112 sneaks in regulation since 2022 (1.22 a game; average swing 6.6 WP points, 3.2 EP), the league sneak's 16.6-point edge over a non-QB run is worth 1.09 WP points and 0.53 points an attempt, 1.32 WP points a game, and 0.23 wins a season (95% interval 0.20 to 0.26), or 11 points. The Eagles' extra edge over other teams' sneaks adds +0.01 wins (-0.12 to +0.12). At the average other team's volume (0.36 sneaks a game) the same play is worth about 0.07 wins a season. The intervals carry the uncertainty in the conversion edge only, not in the win-probability model.

### 6. On 4th and 1 the sneak hardly moves the go line, because on expected points even a handoff clears the break-even everywhere; on study 02's more cautious win-probability model a run clears it at 25 of 99 yard lines and a league sneak at 58

On 4th and 1 (tied, second quarter, even teams), going pays when the conversion chance beats a break-even. On expected points the break-even is 49% at the offense's own 30, 42% at midfield and 50% at the opponent's 25, so a non-QB run (69%) says go anywhere on the field and a league sneak (83%) or the Eagles' (86%) says go anywhere on the field. Study 02's win-probability model puts the break-even at 77% at midfield and 71% at the opponent's 25, and in 6 of the 49 spots in the offense's own half it values a punt above even a sure conversion. On that model a league sneak says go at 58 of the 99 yard lines and the Eagles' sneak at 59, against 25 for a run. I count yard lines because that break-even is jagged and moves between builds (it was 82% at midfield with the data through Week 14), so I would not read a single spot off it. I read the own-half part of that line as a weakness of my win-probability model, which gives too little value to field position there, not as football advice; it goes into study 02's next version. On the 3,997 real 4th-and-1 spots since 2018, study 02's bot says go on 86% with its own conversion model (average 70%), and on 92% when the chance is a league sneak's; the Eagles went for it on 89% of their 65 4th-and-1s since 2022, other teams on 69%.

<p align="center"><img src="go_line.png" width="720" alt="The conversion chance needed to go for it on 4th and 1 at each yard line, on study 02's win-probability model and on expected points."></p>
<p align="center"><sub>The conversion chance needed to go for it on 4th and 1 at each yard line, on study 02's win-probability model and on expected points.</sub></p>

### 7. The push sneak is legal in 2026.

In 2025 it stayed legal: the Packers' proposal to ban pushing or pulling the runner failed at the owners' meeting in Minneapolis on May 21, 2025 (22-10 in favor of the ban, 24 votes needed). In 2026 it is still legal: no team submitted a proposal to ban or change it before the 2026 rule-proposal deadline, and it was not on the agenda of the annual meeting in March 2026. Sources: Associated Press via ABC7, 'NFL receives no tush push ban proposal this year after effort last year to ban it failed' (2026-02-25, [link](https://abc7.com/post/nfl-receives-no-tush-push-ban-proposal-year-effort-last-failed/18649378/)); Fox Sports, '2026 NFL Rule Changes: Tush Push to Stay; 5 Proposals to be Voted on' (2026-03-25, [link](https://www.foxsports.com/stories/nfl/2026-nfl-rule-changes-tush-push-stay-5-proposals-voted)); NPR, 'The tush push lives on. NFL teams vote to keep the controversial play' (2025-05-21, [link](https://www.npr.org/2025/05/21/nx-s1-5406206/nfl-tush-push-ban-owners-vote-football)). Checked 2026-12-08.

## Method

- **Plays:** 3rd and 4th downs with 1 or 2 yards to go, 2018-2026, regular season and playoffs, runs and passes (kneels and spikes out; plays wiped out by a penalty are not in the play-by-play as runs or passes, so a sneak erased by a false start is not counted). Converted = gained the distance or scored, the same rule as study 02's conversion model.
- **QB sneak:** a designed run (not a scramble) by a player listed at quarterback in the nflverse players table, from under center (`shotgun` = 0), charted up the middle or through a guard gap, on 1-2 yards to go. Other quarterback designed runs (outside the guards, or from shotgun) are their own group; scrambles and sacks count as passes, because a pass was called. The play-by-play has no formation or push flag, so a sneak with a push and one without look the same.
- **How good is the definition:** of 1,666 sneaks, 1,336 are charted up the middle and 330 through a guard gap; 23 (1.4%) gained 5+ yards, a rough upper bound on designed keepers caught by the definition. The play text names a sneak only 14 times and not since 2021, so text cannot be the definition. Left out: 121 under-center quarterback runs outside the guards (33% of them gained 5+ yards, so many are keepers, not sneaks), 146 inside runs from shotgun, and 52 under-center quarterback plays with no charted direction (converted 10%; mostly fumbled or aborted snaps), which one robustness version counts as failed sneaks. I read the sample in `sneak_definition_sample.csv` (30 counted sneaks, 15 under-center quarterback runs not counted) against the play text.
- **Adjusted rates:** a logit of conversion on play type with 1 or 2 yards to go, field position (goal line 1-2, 3-10, 11-50, own half), 4th down, the offense's pregame spread and season. Each play is then scored as every play type and the predictions averaged, so the rates compare play types in the same mix of situations. Intervals resample whole games. `models.txt` has the same model with errors clustered by game.
- **The Eagles against other teams:** the same adjustment among sneaks with an Eagles indicator; a game bootstrap; a permutation test that shuffles the Eagles label within season and distance; a chi-square test of whether teams' sneak rates (teams with 10+ sneaks) spread more than binomial chance; empirical-Bayes shrinkage toward the league; year-to-year and odd/even-week correlations of team sneak rates.
- **Value:** points: the edge in conversion chance x the average EPA of a converted play minus a failed one (by down). Win probability: for each of the Eagles' sneaks, study 02's win-probability model after a first down past the sticks (its median extra yards) minus after a failure (4th down: the other team takes over at the spot; 3rd down: 4th down at the same spot). Per game uses the Eagles' sneaks per game since 2022; per season multiplies by 17.
- **Go line:** for a 4th-and-1 state at every yard line, break-even = (best kick - fail) / (convert - fail), from study 02's win-probability model and its field-goal and punt models, and again on expected points (EP of a 1st-and-10 by yard line from the play-by-play, 2018-2025).
- **Rule status and names:** checked against news on 2026-12-08 (sources in finding 7).

**In equations**

- $`\Pr(\text{convert}) = \text{logit}^{-1}(\alpha + \beta_{\text{play type}} + \gamma_{\text{distance}} + \delta_{\text{field position}} + \eta\,\text{4th} + \lambda\,\text{spread} + \tau_{\text{season}})`$; adjusted rate for type $`k`$ = mean over all plays of the prediction with type set to $`k`$.
- Value per attempt $`= \Delta p \times (V_{\text{convert}} - V_{\text{fail}})`$, with $`V`$ in expected points or win probability; per season $`=`$ value per attempt $`\times`$ sneaks per game $`\times 17`$.
- Break-even on 4th down: $`p^* = \dfrac{V_{\text{best kick}} - V_{\text{fail}}}{V_{\text{convert}} - V_{\text{fail}}}`$; go when $`p > p^*`$.

## Validation

- Refit on sneaks and non-QB runs only, the sneak's edge holds in 9 versions (main, Eagles left out, 2022-2026 only, before 2022 only, strict up-the-middle sneaks, goal line left out, penalty plays left out, regular season only, botched under-center snaps counted as failed sneaks): +13.0 to +17.8 points, every interval above zero.
- The Eagles test is run three ways that agree: a game bootstrap of the adjusted gap, a permutation test within season and distance (5,000 shuffles, p = 0.46), and a chi-square test of whether any team's sneak rate stands out (p = 0.24; 0.24 without the Eagles).
- Stability before value: team sneak rates show no sign of repeating year to year (r = -0.06, 95% interval -0.43 to +0.27, intervals resample teams) or between odd and even weeks (r = +0.20), so I price the play, not a team's skill at it.
- The sneak definition is checked against the play text: 1.4% of counted sneaks gained 5+ yards, and the sample of counted and excluded plays is in `sneak_definition_sample.csv`.
- The go line is drawn twice, on study 02's win-probability model and on expected points; they disagree in the offense's own half, where the win-probability model values a punt above a sure first down at 6 of 49 spots. I report both and flag the first as a model weakness.
- Logic tests on made-up plays (`tests/test_short_yardage.py`) check the sneak definition, the conversion rule, the break-even formula, the permutation test and the standardized rates.

## Limitations

- Play type is the offense's choice. Teams sneak when the quarterback and line suit it and the yard to gain is short, which can flatter the sneak; holding the distance in whole yards does not tell a long 1 from inches.
- Defenses know a sneak is likely on 3rd and 1 and still lose to it most of the time; a team that sneaked on every short down might see a different defense.
- The definition will miss sneaks charted outside a guard and catch a few quarterback draws from under center; the robustness versions move the edge by a few points at most. It also reads a player's position from the current nflverse players table, so a quarterback now listed elsewhere (Taysom Hill is listed at tight end) has his under-center sneaks counted as non-QB runs; that moves a few dozen plays out of 16,000.
- Plays wiped out by penalties are not counted, so a sneak that drew a false start or an offside is missing in both directions.
- The value intervals carry the conversion-edge uncertainty only. Study 02's win-probability model compresses the value of field position in the offense's own half (finding 6), so the win values are a floor next to the expected-points ones.
- 2026 is partial (through Week 16), and the Eagles' 2026 sneaks are few because their starting quarterback is out.

## Next steps

- Add participation data (formation and personnel) to tell a push sneak from a plain one and to count plays wiped out by penalties.
- Fix the field-position compression in study 02's win-probability model that the own-half go line exposed, then redraw this line.
- Price the 2nd-down and 1st-and-goal sneaks the Eagles also run, and the cost of a sneak ban for each team's short-yardage plan.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.short_yardage
```
Code: [`projects/short_yardage.py`](../../projects/short_yardage.py). Builds on [study 02](../02-fourth-down-bot/) (`nflan/wp.py`, `nflan/fourth.py`).

## Files in this folder

| File | What it holds |
|---|---|
| [`conversion_by_play_type.csv`](conversion_by_play_type.csv) | Raw conversion by play type and distance with Wilson 95% intervals |
| [`robustness_sneak_edge.csv`](robustness_sneak_edge.csv) | The sneak-minus-run edge under each sample and definition, with game-bootstrap intervals |
| [`usage_by_season.csv`](usage_by_season.csv) | Sneak share of 3rd/4th-and-1 plays and sneaks per game, the Eagles and the rest of the league, by season |
| [`sneak_conversion_by_season.csv`](sneak_conversion_by_season.csv) | Sneak conversion by season, the Eagles and the rest, with 95% intervals |
| [`team_sneaks_push_era.csv`](team_sneaks_push_era.csv) | Every team's sneaks since 2022: attempts, conversions, raw and shrunk rates |
| [`go_line_4th_and_1.csv`](go_line_4th_and_1.csv) | 4th and 1 at every yard line: conversion model, win probability after converting, failing and kicking, and both break-evens |
| [`fourth_and_one_calls.csv`](fourth_and_one_calls.csv) | Every real 4th and 1 since 2018 with the bot's break-even and call |
| [`ep_first_and_ten.csv`](ep_first_and_ten.csv) | Expected points of a 1st-and-10 by yard line, used for the expected-points break-even |
| [`sneak_definition_sample.csv`](sneak_definition_sample.csv) | A random sample of plays counted as sneaks and of under-center quarterback runs not counted, with the play text |
| [`models.txt`](models.txt) | The conversion logit with errors clustered by game |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 16 Two-Point Decisions](../16-two-point-decisions/) &nbsp;|&nbsp; [18 Separation and CPOE →](../18-separation-cpoe/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Short Yardage*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/17-short-yardage</sub>
