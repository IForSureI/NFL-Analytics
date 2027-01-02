<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 01 Flag Audit](../01-flag-audit/) &nbsp;|&nbsp; [03 Sack Leverage →](../03-sack-leverage/)</sub>

# 02 Fourth-Down Bot
### How often do coaches go when the math says go?

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2006-2026](https://img.shields.io/badge/seasons-2006--2026-1d2433) ![method: gradient boosting](https://img.shields.io/badge/method-gradient%20boosting-c2410c) ![method: win probability](https://img.shields.io/badge/method-win%20probability-c2410c) ![method: decision analysis](https://img.shields.io/badge/method-decision%20analysis-c2410c) ![method: game bootstrap](https://img.shields.io/badge/method-game%20bootstrap-c2410c)

**TL;DR**

- I built a win-probability model that comes close to nflfastR out of sample (Brier 0.1494 vs 0.1481 on 80,613 plays) and a fourth-down bot on top of it. Its conversion, field-goal and punt models, fit on 2016-2023, all beat the league average on 2024-2026, and a bot fit on those seasons alone changes 3.9% of the recommendations and leaves the go rate and every team on the card inside their intervals.
- Coaches now go for it in 62% of clear go spots, up from 41% in 2018. Only spots that stay go spots when the models are refit are counted. The held-out test caught an error in the punt model; before the fix these read 57% and 38%.
- The team card is a description, not a ranking: a team's lost win probability in odd weeks predicts its even weeks at r = 0.13, and 8 of 32 teams clear the league median this season.

<p align="center"><img src="go_rate_trend.png" width="720" alt="Go rate when going adds 2+ win-probability points."></p>
<p align="center"><sub>Go rate when going adds 2+ win-probability points.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Brier score, my WP model (out of sample) | **0.1494** |
| Brier score, nflfastR (same plays) | **0.1481** |
| Agreement with nflfastR (r) | **0.993** |
| Test plays | **80,613** |
| Go rate in clear go spots, 2018 | **41%** |
| Go rate in clear go spots, 2025 | **62%** |
| Median standard error of the go-vs-kick margin (WP points) | **1.35** |
| 4th-down conversion Brier, held out 2024-2026 (league average) | **0.2232 (0.2477)** |
| Field-goal Brier, held out (league average) | **0.1142 (0.1281)** |
| Punt start RMSE in yards, held out (league average) | **10.0 (14.3)** |
| Recommendations that change with components fit on 2016-2023 only | **3.9% (3.5% to 4.3%)** |
| Team card, odd vs even weeks r | **0.13** |
| Team card, year-to-year r | **0.09** |
| Longest field goal the bot offers | **56 yards** |

## Why it matters for a club

- **Game day:** the same engine could produce a pregame go/kick chart by field position and distance for the head coach's call sheet.
- **Post-game review:** every fourth down graded against the best option, so the staff argues about inputs (our kicker, our short-yardage offense) rather than outcomes.
- **Front office:** the league-wide go rate is the solid number here. The team card is too noisy to judge a coach on one season.

## The question

**When the math says go for it on fourth down, how often do coaches go, and can the cost be pinned on a team?**

**Inspired by:** Brett Kollmann, [Are analytics ruining football?](https://www.youtube.com/watch?v=FOnQFk5qy-4) (judge the decision apart from the play), and Michael MacKelvie, [Passing is better...so, why run?](https://www.youtube.com/watch?v=pPXZlK9puqw) (coaches lag the math). Method follows the public idea of Ben Baldwin's [nfl4th](https://github.com/nflverse/nfl4th), rebuilt from scratch in Python.  

## Data

nflverse play-by-play 2006-2026.

## Results

### 1. The win-probability model comes close to nflfastR out of sample.

Trained on 2006-2023 and tested on 80,613 plays from 2024-25: Brier score 0.1494, against 0.1481 for nflfastR's spread-adjusted model on the same plays (lower is better). Mine is 0.0013 behind theirs. The two agree at r = 0.993. Calibration sits close to the 45-degree line.

<p align="center"><img src="wp_calibration.png" width="720" alt="Out-of-sample calibration of my win-probability model, 2024-25."></p>
<p align="center"><sub>Out-of-sample calibration of my win-probability model, 2024-25.</sub></p>

### 2. Coaches go for it far more than they used to.

In clear go spots (going adds 2+ win-probability points and still adds some when the models are refit, score within 16, outside the last 5 minutes), teams went 41% of the time in 2018 (95% interval 35% to 47%, 281 spots) and 62% in 2025 (56% to 66%, 379 spots). 2026 so far: 55% on 300 spots (50% to 61%), which overlaps the 2025 interval. The rise does not depend on the 2-point line: at a 1-point line the rate went from 27% to 43%, at 5 points from 48% to 72%.

### 3. How sure is the bot?

I refit the win-probability, conversion, field-goal and punt models on 30 resamples of games. The typical fourth down's go-versus-kick margin moves by 1.35 win-probability points (median standard error). 44% of calls that miss the best option by 1+ point still miss it in 95% of refits, and 64% of 2+ point go spots stay go spots. Only those are charged or counted.

### 4. All three component models beat the league average on seasons they never saw; 2 of 3 also beat a simple table (the fourth-down conversion model only ties it).

I fit the conversion, field-goal and punt models on 2016-2023 and scored them on 2024-2026 (2026 through Week 16), seasons the fit never saw. Intervals are 95%, from resampling whole games, and the model and its baselines are scored on the same resampled games. On 2,437 fourth-down tries the conversion model predicted 53.6% and 55.9% converted; its Brier score is 0.2232 (0.2173 to 0.2289), against 0.2477 for the league-average rate and 0.2249 for a distance-only table. On 3,307 field goals it predicted 84.9% made and 84.9% were; Brier 0.1142 (0.1073 to 0.1213), against 0.1281 and 0.1163. On 5,595 punts the opponent's start is off by 10.0 (9.6 to 10.4) yards (RMSE), against 14.3 for one league-average start and 11.0 for the average net punt from the spot; the model's average miss is -0.6 yards (-0.9 to -0.4). Inside the 55-yard range the bot offers, the field-goal model only ties the distance table. The table has every difference with its interval, and `holdout_calibration.csv` has predicted against actual by bin with counts.

**Held-out scores, fit on 2016-2023 and scored on 2024-2026.** Lower is better. The simple table is the training-season rate by distance (conversion and field goals) or the training-season average net punt from the spot. A difference whose interval stays below zero is a win for the model.

| Component (test plays) | Score | Model | League average | Simple table | Model minus league average | Model minus table |
|---|---|---|---|---|---|---|
| Conversion, 4th downs (2,437) | Brier | 0.2232 | 0.2477 | 0.2249 | -0.0245 (-0.0302 to -0.0190) | -0.0016 (-0.0034 to +0.0001) |
| Conversion, 4th downs (2,437) | Log loss | 0.6372 | 0.6886 | 0.6408 | -0.0515 (-0.0641 to -0.0390) | -0.0037 (-0.0079 to +0.0005) |
| Conversion, 3rd and 4th downs (22,867) | Brier | 0.2116 | 0.2431 | 0.2134 | -0.0315 (-0.0335 to -0.0296) | -0.0017 (-0.0022 to -0.0012) |
| Conversion, 3rd and 4th downs (22,867) | Log loss | 0.6095 | 0.6794 | 0.6141 | -0.0698 (-0.0742 to -0.0654) | -0.0046 (-0.0057 to -0.0034) |
| Field goal, all attempts (3,307) | Brier | 0.1142 | 0.1281 | 0.1163 | -0.0140 (-0.0175 to -0.0105) | -0.0021 (-0.0033 to -0.0009) |
| Field goal, all attempts (3,307) | Log loss | 0.3679 | 0.4243 | 0.3729 | -0.0564 (-0.0679 to -0.0450) | -0.0050 (-0.0084 to -0.0016) |
| Field goal, 55 yards and in (3,049) | Brier | 0.1048 | 0.1146 | 0.1055 | -0.0097 (-0.0125 to -0.0071) | -0.0006 (-0.0016 to +0.0003) |
| Field goal, 55 yards and in (3,049) | Log loss | 0.3448 | 0.3903 | 0.3469 | -0.0456 (-0.0556 to -0.0352) | -0.0021 (-0.0052 to +0.0012) |
| Punt, opponent's start (5,595) | RMSE, yards | 9.97 | 14.29 | 10.96 | -4.31 (-4.57 to -4.05) | -0.98 (-1.10 to -0.88) |

<p align="center"><img src="holdout_components.png" width="720" alt="The conversion, field-goal and punt models on seasons they were not fit on: predicted against actual, with the number of plays in each bin."></p>
<p align="center"><sub>The conversion, field-goal and punt models on seasons they were not fit on: predicted against actual, with the number of plays in each bin.</sub></p>

### 5. Fit on the training seasons only, the bot changes 3.9% of its recommendations, and the headline numbers hold.

I rebuilt the bot with the three component models and the field-goal range fit on 2016-2023 only, and rescored all 11,367 fourth downs of 2024-2026 (810 games). The recommendation changed on 442 of them, 3.9% (95% interval 3.5% to 4.3%); 411 are go against kick and 31 are field goal against punt. They are the close calls: the median go-versus-kick margin on a flipped call is 0.14 win-probability points, against 1.53 for all fourth downs, and 28 of the 4,739 calls with a margin of 2+ points flipped. Of the 1,531 calls the headline numbers are built from (clear go spots and charged misses), 4 flipped. Go rate in clear go spots, 2024: 59% with the production bot, 60% held out; 2025: 62% with the production bot, 62% held out; 2026: 55% with the production bot, 57% held out. Win probability lost per team-game on charged calls, production and held out, 2025: 1.50 and 1.41; 2026: 1.59 and 1.45. The 2026 team card correlates r = 0.983 between the two versions; the average team moves 0.15 points per game and the largest move is MIN (2.25 to 1.70); the same three teams lose the most. By the rule I set before running it (a go rate outside its 95% interval, a team outside its 90% interval, or the two team cards correlating below 0.90), the headline numbers do not move. With the win-probability model also held to 2006-2023, 12.8% of recommendations change (12.2% to 13.4%). So the recommendations depend more on which seasons train the win-probability model than on which seasons train the three components. I have not rebuilt the go rate or the team card with every model held out.

### 6. The held-out test caught a punt model that was one number; fixing it moved the published numbers.

Until Nov. 15, 2026 a sign error in a monotone constraint made the punt model return the same opponent start, its own 24-yard line, from every punt spot. That is the league-average row in the table above: 14.3 yards of error against 10.0 for the corrected model. The correction changed the recommendation on 6.7% of the 34,648 fourth downs since 2018 (857 from punt to go, 1,367 from go to punt, 85 other). Graded the old way, with one league-average start for every punt, the go rate in clear go spots was 38% in 2018 and 57% in 2025 (367 and 485 spots); corrected it is 41% and 62%. The team card's odd-against-even r went from 0.15 to 0.13 and its year-to-year r from 0.20 to 0.09; the three most costly 2026 teams were DEN, HOU, IND and are now DEN, HOU, BAL. The go rate still rises and the team card is still mostly noise; the levels are what changed. Every other number on this page is from the corrected model.

### 7. 2026 team card (regular season): a description, not a ranking.

Most win probability lost per game on charged calls: DEN (3.7, 90% interval 2.4 to 5.1), HOU (3.1, 90% interval 1.9 to 4.4), BAL (2.7, 90% interval 1.4 to 4.1). Least: DET (0.2, 90% interval 0.0 to 0.6), JAX (0.4, 90% interval 0.1 to 0.8), TB (0.6, 90% interval 0.1 to 1.2). Does it repeat? Odd weeks against even weeks of the same season, r = 0.13 (256 team-seasons, 2018-2025); one season to the next, r = 0.09. That is mostly noise, so the card describes what happened and does not rank coaches. This season 8 of 32 teams have an interval that clears the league median.

<p align="center"><img src="team_scorecard.png" width="720" alt="Win-probability points lost per game on charged fourth-down calls, this season, with 90% intervals."></p>
<p align="center"><sub>Win-probability points lost per game on charged fourth-down calls, this season, with 90% intervals.</sub></p>

### 8. Sanity checks.

4th-and-1 at midfield, tied, early, even teams: going adds 1.3 WP points. 4th-and-10 at your own 20: going costs 6.8.

## How the bot works

- **Win probability:** gradient-boosted trees on score, clock, field position, down and distance, timeouts, the second-half kickoff and the point spread. Like nflfastR, the spread fades as the game goes on and a lead counts more late. Monotone constraints keep it football-logical (more points ahead never lowers WP).
- **Go:** P(convert) from every 3rd and 4th down since 2016, by distance, field position and the offense's pregame spread (a better offense converts more), x WP after a first down (median extra yards by distance), plus (1 - P) x WP with the opponent taking over at the spot.
- **Field goal:** make probability by distance, dome and season, then WP after +3 and a kickoff (season-average drive start) or after a miss (opponent at the spot of the kick or the 20). No kick longer than 56 yards is offered. That is the longest distance at which coaches still kick on at least a quarter of fourth downs; 378 of 11,732 attempts since 2016 were longer, and their make rate reflects strong legs and good conditions, not an average kicker.
- **Punt:** opponent's expected next start from the punt spot (never deeper for a punt from farther back), then WP.
- **Held-out test:** each component is fit on 2016-2023 and scored on 2024-2026. Conversion and field goals are scored by Brier score and log loss against the training seasons' league-average rate and a distance-only table of training rates; punts by root mean squared error against the training average start and the training average net punt (41.2 yards, touchback at the 20). The held-out bot uses those fits, the field-goal range from the training seasons (55 yards) and the same win-probability model, and is graded by the same refit rule.
- **Grading:** a call is charged only when it misses the best option by 1+ WP point and the miss survives the refits (finding 3).

**In equations**

- $`\text{WP}_{\text{go}} = P(\text{convert})\cdot \text{WP}(\text{first down}) + \big(1 - P(\text{convert})\big)\cdot \text{WP}(\text{opponent ball at the spot})`$
- $`\text{WP}_{\text{FG}} = P(\text{make})\cdot \text{WP}(+3,\ \text{kickoff}) + \big(1 - P(\text{make})\big)\cdot \text{WP}(\text{opponent ball after a miss})`$
- A call is charged $`\max_k \text{WP}_k - \text{WP}_{\text{call}}`$ only when that gap is at least 1 point and its 5th percentile across game-bootstrap refits is above zero. Brier score $`= \frac{1}{N}\sum_i (p_i - y_i)^2`$.

## Validation

- Trained on 2006-2023, tested on 80,613 plays from 2024-25: Brier 0.1494 vs nflfastR 0.1481 on the same rows; r = 0.993.
- Calibration plot under result 1: predicted vs actual win rate by bin, close to the 45-degree line.
- The conversion, field-goal and punt models are fit on 2016-2023 and scored on 2024-2026 (result 4): Brier score and log loss against the league-average rate and a distance-only table for the two probability models, RMSE against two baselines for punts, each with a 95% interval from resampling games. Calibration by bin with counts is in `holdout_calibration.csv` and the figure under result 4.
- A second bot built only from the 2016-2023 fits rescored every 2024-2026 fourth down (result 5): 3.9% of recommendations change, and the rule for whether the headline numbers move was written before the run.
- The win-probability, conversion, field-goal and punt models are refit on 30 resamples of games, so every recommendation carries a standard error.
- The team card is tested for repeatability before it is read: split-half r = 0.13, year-to-year r = 0.09.
- Football sanity checks: 4th-and-1 at midfield favors going (+1.3 WP), 4th-and-10 at your own 20 favors kicking (-6.8). The bot's arithmetic is unit-tested on a made-up model (`tests/test_logic.py`).
- Monotone constraints keep the model football-logical (a bigger lead never lowers WP).

## Limitations

- One average team: it knows the pregame spread, not a team's QB, kicker or short-yardage offense.
- The bot that grades 2018-2026 uses conversion, field-goal and punt models fit on all of 2016-2026, so it has seen the plays it grades. Findings 4 and 5 test the same models on seasons they had not seen; the published numbers still come from the all-seasons fit.
- The held-out test has three seasons, one of them partial (3,412 fourth downs in 2026). Fourth-down tries and field-goal attempts are the ones coaches chose, so the test covers the spots coaches try from, not every spot the bot scores.
- In the held-out bot the drive start after a kickoff is still each test season's own average, and the win-probability model is the production one (trained through 2025); the last line of finding 5 holds the win-probability model out too.
- The before-the-fix numbers in finding 6 are a regrade in the same run, with one league-average start for every punt in the bot and in each refit. They are not read from the earlier page.
- The extra yards gained on a conversion are a training-season median by distance, and the test seasons differ a little (2 yards to go: 4 in training, 3 in the test seasons; 3-4 yards to go: 5 in training, 4 in the test seasons).
- The refits vary the win-probability, conversion, field-goal and punt models. The field-goal range and the kickoff start are held fixed, so the true uncertainty is larger than finding 3 shows.
- Third downs feed the conversion model. Defenses play fourth down differently, which a 4th-down flag only partly covers.
- The production win-probability model is trained through 2025, so seasons through 2025 are scored in sample and only 2026 is out of sample. The 2024-25 test in finding 1 uses a separate model trained through 2023.
- No clock management beyond fixed play lengths, and fake punts count as "go".

## Next steps

- Team-specific inputs: the offense's short-yardage success and the kicker's range.
- Two-point decisions and end-of-half clock management.
- A one-page in-game chart per opponent.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.fourth_down_bot
```
Code: [`nflan/wp.py`](../../nflan/wp.py), [`nflan/fourth.py`](../../nflan/fourth.py), [`projects/fourth_down_bot.py`](../../projects/fourth_down_bot.py)

## Files in this folder

| File | What it holds |
|---|---|
| [`fourth_downs_scored.parquet`](fourth_downs_scored.parquet) | Every fourth down with WP for go, field goal and punt, and the refit standard errors |
| [`holdout_scores.csv`](holdout_scores.csv) | Held-out scores for the conversion, field-goal and punt models and their baselines, with 95% game-bootstrap intervals |
| [`holdout_calibration.csv`](holdout_calibration.csv) | Held-out calibration: predicted against actual by bin, with counts |
| [`holdout_fourth_downs.parquet`](holdout_fourth_downs.parquet) | Every test-season fourth down with the production and the training-seasons-only recommendation |
| [`holdout_team_card.csv`](holdout_team_card.csv) | The team card under both versions of the bot |
| [`team_scorecard.csv`](team_scorecard.csv) | WP points lost per game by team and season, with 90% intervals |
| [`go_rate_when_math_says_go.csv`](go_rate_when_math_says_go.csv) | Go rate in clear go spots by season, with spots and Wilson intervals |
| [`costliest_calls_current_season.csv`](costliest_calls_current_season.csv) | The current season's most expensive calls |
| [`wp_calibration_2024_2025.csv`](wp_calibration_2024_2025.csv) | Calibration bins for the out-of-sample test |
| [`kickoff_start_by_season.csv`](kickoff_start_by_season.csv) | Average drive start after a kickoff, used by the bot |
| [`model_summary.txt`](model_summary.txt) | Out-of-sample Brier scores, test plays and the field-goal range |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 01 Flag Audit](../01-flag-audit/) &nbsp;|&nbsp; [03 Sack Leverage →](../03-sack-leverage/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Fourth-Down Bot*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/02-fourth-down-bot</sub>
