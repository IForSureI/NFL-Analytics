<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 15 Third Downs and the Red Zone](../15-third-down-luck/) &nbsp;|&nbsp; [17 Short Yardage →](../17-short-yardage/)</sub>

# 16 Two-Point Decisions
### Inconclusive, because my win-probability model is not precise enough at one-point steps to grade the call

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2015-2026](https://img.shields.io/badge/seasons-2015--2026-1d2433) ![method: win probability](https://img.shields.io/badge/method-win%20probability-c2410c) ![method: decision analysis](https://img.shields.io/badge/method-decision%20analysis-c2410c) ![method: game bootstrap](https://img.shields.io/badge/method-game%20bootstrap-c2410c) ![method: Wilson intervals](https://img.shields.io/badge/method-Wilson%20intervals-c2410c) ![method: out-of-sample test](https://img.shields.io/badge/method-out--of--sample%20test-c2410c)

**TL;DR**

- Inconclusive: study 02's win-probability model is not precise enough at one-point steps to grade try calls. It charges 2,904 calls since 2018, 98% of the points for kicking, but 98% of all the points it charges sit on calls a smooth benchmark puts under a quarter of a point, so my bet that coaches kick too often is untested and the team card (odd vs even weeks r = 0.01, -0.09 to 0.10) does not rank anyone.
- The rates are solid: a two-point try converts 47.8% of the time (95% interval 45.3% to 50.4%, 1,503 tries since 2015), with no measurable difference by era (p = 0.87) or team (p = 0.37). Held out on 2024-2026 it converted 44.8% against 48.9% predicted; extra points are made 94.5% of the time and the distance-and-roof model only ties the league rate and loses to a plain distance table.
- Late in games the model's one-point steps miss real win rates (down 2 to down 1 it adds 11 points, the data 5.5), and the data alone are too thin to settle those spots. The fix is a win-probability model built to be smooth in score; until then, only the call-sheet cells where both models agree are worth carrying.

<p align="center"><img src="call_sheet.png" width="720" alt="Go for two (green) or kick (orange) by score margin and minutes left in the fourth quarter, even teams; a letter only where 95% of refits and the smooth benchmark pick the same side."></p>
<p align="center"><sub>Go for two (green) or kick (orange) by score margin and minutes left in the fourth quarter, even teams; a letter only where 95% of refits and the smooth benchmark pick the same side.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Two-point conversion rate since 2015 (95% interval) | **47.8% (45.3% to 50.4%)** |
| Extra-point make rate since 2015 (95% interval) | **94.5% (94.1% to 94.8%)** |
| Two-point rate differs by era / by team (p) | **0.87 / 0.37** |
| Two-point rate held out, 2024-2026 (predicted) | **44.8% (48.9%)** |
| Extra points held out: made (predicted) | **95.5% (93.6%)** |
| Tries scored, regulation | **12,666** |
| Charged calls: kicks / two-point tries | **2,825 / 79** |
| Share of charged win probability from kicking (model) | **98%** |
| Charged points on calls the benchmark puts under 0.25 points | **98%** |
| Calls charged by both the model and the benchmark | **15** |
| Median standard error of the go-for-two margin (WP points) | **0.77** |
| Team card, odd vs even weeks r (95% interval) | **0.01 (-0.09 to 0.10)** |
| Team card, year-to-year r | **0.13 (-0.03 to 0.27)** |

## Why it matters for a club

- **Head coach's call sheet and game management:** the call sheet (hero figure, `call_sheet.csv`) is the two-point chart a coach carries, with a letter only where two different win-probability models agree; blank cells are coin flips where the staff's read of the matchup should decide.
- **Post-game review:** every try graded against the better option and charged only when the miss survives the refits. This study shows why a review should also check the grade against a second model before blaming a call: most of what one model charges here is the model.
- **Analytics staff:** the two-point rate (one league number, no team or era effect) and the extra-point rate are ready to use; the win-probability model needs to be smooth in score before it grades tries, and finding 6 is the test it has to pass.
- **Front office:** the team card does not repeat and is built on the model's steps, so it is not a basis for judging a head coach.

## The question

**After a touchdown, when should a team go for two, and who loses win probability by getting it wrong?**

After a touchdown, kick the extra point or go for two? I wrote down two bets before I looked: that coaches still kick too often, so most of the win probability lost on try decisions comes from kicking when going for two was worth more, and that a team's cost on these calls repeats enough to rank teams. I scored every try after a touchdown from 2018-2026 with the win-probability model from [study 02](../02-fourth-down-bot/), a league two-point rate and an extra-point model, and charged a call only when its miss survives the models' uncertainty. Study 02's next steps listed this question. Before reading the grades I checked whether the model can price the one-point steps a try decision turns on; it cannot, and most of this page is about why.

**Inspired by:** the two-point calculator in Ben Baldwin's [nfl4th](https://github.com/nflverse/nfl4th) and the old two-point charts coaches still carry, rebuilt here on my own model; Brett Kollmann, [Are analytics ruining football?](https://www.youtube.com/watch?v=FOnQFk5qy-4) (judge the decision apart from the play). The smooth benchmark is Hal Stern's normal model of the final margin (1991).  

## Data

nflverse play-by-play 2015-2026 (2026 through Week 16): 1,503 two-point tries and 15,178 kicked extra points since the kick moved back to the 15 in 2015, and 12,666 tries after touchdowns in regulation from 2018-2026 (1,192 of them two-point tries). The win-probability model is trained on 2006-2025.

## Results

### 1. A two-point try converts 47.8% of the time, and the rate does not differ by era or by team.

Since 2015, 47.8% (45.3% to 50.4%) of 1,503 two-point tries converted (95% Wilson interval). By era: 2015-2017: 46.7% (41.2% to 52.3%) on 306 tries; 2018-2021: 48.6% (44.5% to 52.7%) on 560 tries; 2022-2026: 47.7% (43.9% to 51.6%) on 637 tries. A test that every era has the same rate gives p = 0.87, and the same test across seasons p = 0.57. Across the 32 teams (2018-2025, 20 to 55 tries each) the test gives p = 0.37; the spread of true team rates is about 1.6 points once coin-flip noise is taken out, and DAL and LAC fall outside the band where 95% of teams would land if every team had the league rate, against about 1.6 by chance. A team's rate one season predicts its next at r = -0.11 (-0.28 to 0.06, 137 pairs of seasons with 3+ tries each). Adding the offense's pregame spread does not help out of sample (finding 3), so the bot uses one league rate for every team. A two is worth the same expected points as a kick at a 47.2% rate, so in expected points alone the two is slightly ahead; everything else is in the win-probability model.

<p align="center"><img src="rates_by_season.png" width="720" alt="Two-point and extra-point success by season, with 95% Wilson intervals."></p>
<p align="center"><sub>Two-point and extra-point success by season, with 95% Wilson intervals.</sub></p>

<p align="center"><img src="two_point_by_team.png" width="720" alt="Each team's two-point rate against its number of tries; the shaded band is where 95% of teams would land if all had the league rate."></p>
<p align="center"><sub>Each team's two-point rate against its number of tries; the shaded band is where 95% of teams would land if all had the league rate.</sub></p>

### 2. Extra points are made 94.5% of the time, more often under a roof, and the rate has moved across seasons.

Of 15,178 kicked tries since 2015, 94.5% (94.1% to 94.8%) were good. The model (distance, distance squared, roof) gives a standard 33-yard try 94.2% outdoors and 95.6% under a roof; the raw rates are 94.0% (10,670 kicks) and 95.5% (4,508). The make rate is not flat across seasons (p = 0.010); `rates_by_season.csv` has every season.

### 3. The two-point rate holds on seasons it never saw; the extra-point model only ties the league rate and loses to a plain distance table.

Fit on 2015-2023 and scored on 2024-2026: the two-point rate was 48.9% in training and 44.8% (39.9% to 49.9%) on 377 test tries. Adding the offense's spread (+0.033 log-odds per point) changes the Brier score by -0.0020 (-0.0072 to +0.0029, league rate minus the spread model). On 3,731 test extra points the model predicted 93.6% and 95.5% were made; its Brier score is 0.0434 (0.0379 to 0.0496) against 0.0427 for the training seasons' league rate and 0.0426 for a distance table, a difference of +0.0007 (-0.0010 to +0.0024). Almost every try is from 33 yards, so distance has little to work with, and the test seasons made more kicks than the model expected. The rates barely move the answer: with the test seasons' 95.5% extra-point rate, 0.5% of recommendations change (0 charged calls); with the two-point rate at the low or high end of its interval, 2.4% and 2.3% (0 and 0 charged calls). Finding 10 shows the win-probability model moves it far more.

<p align="center"><img src="holdout_rates.png" width="720" alt="Both success-rate models on 2024 on, fit on 2015-2023: predicted against actual with 95% intervals."></p>
<p align="center"><sub>Both success-rate models on 2024 on, fit on 2015-2023: predicted against actual with 95% intervals.</sub></p>

### 4. On average, the win-probability model values the try's points about right.

Made or missed is close to a coin the coach does not control, so the gap in real win rates between made and missed tries measures what the points are worth. On 13,235 made and 787 missed extra points (2015-2025), the model says the point is worth 4.6 win-probability points and the real gap is 6.3; model minus real is -1.8 points (-4.5 to +0.9). For two-point tries (667 made, 732 missed) the model says 8.1 and the real gap is 9.3, a difference of -1.2 points (-4.9 to +2.5). These seasons are in the model's training data; with the model trained through 2023 and only the 2024-2025 tries, missed extra points won -8.4 points (-15.9 to -0.8) against the model on 112 misses. That checks the average value of a point. A try decision turns on the step from one exact margin to the next, which findings 5 and 6 check.

### 5. The model charges big misses where a smooth benchmark says the call is worth almost nothing.

In expected points the two options differ by 0.012 points (47.8% x 2 against 94.5% x 1), so early in a game neither can be worth a full win-probability point. The benchmark (the final margin is normal around today's margin, standard deviation 13.45 points over a game) agrees: its largest go-for-two margin on any try is 0.11 points in the first quarter, 0.17 in the second and 0.30 in the third. Study 02's model puts 70% of first-quarter tries, 45% of second-quarter and 34% of third-quarter tries at 1+ point (median 1.66, 0.84 and 0.56), and picks the same side as the benchmark on 12% of first-quarter tries. 98% of the win probability it charges sits on calls the benchmark puts under a quarter of a point, and 0.6% on calls the benchmark also puts at 1+ point. All 10 of the model's costliest calls of 2026 are in the first half; the top one is LA's kick at 6-0 in quarter 1 (Week 3, LA at DEN), charged 6.54 points, which the benchmark puts at 0.00. The cause is the trees' steps from one margin to the next at margins that are rare early in games; the refits share them, so they survive the uncertainty rule. Read finding 7 with that in mind: the share of charged win probability that comes from kicking is the model's answer, not a tested one, so my first bet is untested.

### 6. Late in games, the model's one-point steps also miss, and the data are too thin to settle the calls.

With 1 to 5 minutes left, first and ten between the own 15 and 40, the team with the ball (2006-2025): down 3 (665 plays): 31.4% won (28.0% to 35.1%), model 30.9%; down 2 (156 plays): 40.4% won (33.0% to 48.2%), model 37.2%; down 1 (279 plays): 45.9% won (40.1% to 51.7%), model 48.6%; tied (590 plays): 58.3% won (54.3% to 62.2%), model 58.8%; up 1 (85 plays): 72.9% won (62.7% to 81.2%), model 72.0%; up 2 (134 plays): 68.7% won (60.4% to 75.9%), model 77.2%; up 3 (319 plays): 83.1% won (78.6% to 86.8%), model 80.9%. Down 2 to down 1 the model adds 11.4 points and the real rate 5.5; up 2 to up 3, 3.8 against 14.4. Up 1 and up 2 both lose to a field goal; the real rates there are within noise of each other, while the model puts 5.2 points between them. Fed those real rates instead of the model, the late try calls read: up 1 after the touchdown, model -2.3 and real win rates +1.7 (-6.1 to +9.7); tied after the touchdown, model +0.8 and real win rates -3.1 (-9.9 to +3.9); down 1 after the touchdown, model -1.2 and real win rates -0.8 (-7.5 to +5.6); down 2 after the touchdown, model +3.9 and real win rates +9.0 (-0.8 to +18.7). The model and the real win rates point opposite ways tied after the touchdown and up 1 after the touchdown, and every real-rate interval spans zero, so even the plain data cannot call these spots yet.

**The late-game steps.** Team with the ball, first and ten between its own 15 and 40, 1 to 5 minutes left, 2006-2025. Real win rate with a 95% Wilson interval against the model's average.

| Margin of the team with the ball | Plays | Won | 95% interval | Model |
|---|---|---|---|---|
| -3 | 665 | 31.4% | 28.0% to 35.1% | 30.9% |
| -2 | 156 | 40.4% | 33.0% to 48.2% | 37.2% |
| -1 | 279 | 45.9% | 40.1% to 51.7% | 48.6% |
| +0 | 590 | 58.3% | 54.3% to 62.2% | 58.8% |
| +1 | 85 | 72.9% | 62.7% to 81.2% | 72.0% |
| +2 | 134 | 68.7% | 60.4% to 75.9% | 77.2% |
| +3 | 319 | 83.1% | 78.6% to 86.8% | 80.9% |

### 7. By the model's own grades, 98% of the charged win probability comes from kicking, 83% of it in the first half.

I refit the win-probability model, the two-point rate and the extra-point model on 30 resamples of games; the typical try's go-for-two margin moves by 0.77 points (median standard error), and 78% of 1-point misses survive. 2,904 calls are charged (2,825 kicks, 79 two-point tries), 8,316 points in all, about 1.64 per team per game in 2025. By quarter (tries, charged, points): Q1: 2,533, 1,483, 4,740; Q2: 3,775, 804, 2,167; Q3: 2,701, 336, 768; Q4: 3,657, 281, 641. At a 0.5-point line 3,230 calls would be charged, at 2 points 1,387; with the refit average as the point estimate, 2,820 (97% from kicking). Only 15 calls (49 points) are charged by both the model and the benchmark, all in the fourth quarter, and 34% of those points come from kicking; the commonest are up 1 after the touchdown and went for two (12); down 4 after the touchdown and kicked (3). Those sit on the field-goal key numbers that finding 6 says neither model prices well.

### 8. By the model's clear spots, teams went for two in 3% of clear go-for-two spots in 2025, but the spots are mostly the model's steps.

In clear go-for-two spots (1+ point, holding in 95% of refits) teams went for two 4% (3% to 7%) of the time in 2018 (317 spots) and 3% (1% to 5%) in 2025 (308 spots); 2026 so far 5% (3% to 8%) (245). In clear kick spots they went for two anyway 4% (2% to 10%) in 2018 and 8% (4% to 15%) in 2025. Across all tries the two-point share went from 10% to 9%.

<p align="center"><img src="compliance.png" width="720" alt="How often teams went for two in the model's clear go-for-two spots and in its clear kick spots, by season."></p>
<p align="center"><sub>How often teams went for two in the model's clear go-for-two spots and in its clear kick spots, by season.</sub></p>

### 9. The call sheet keeps only the calls both models agree on.

For even teams in the fourth quarter, down 2 with 2 minutes left, going for two is worth +6.4 points against the kick; down 1 with a minute left, -1.1; down 8 with 10 minutes left, -1.0; up 5 with 10 minutes left, -2.0. Of the sheet's 330 cells, 16 say go for two and 16 say kick with both the refits and the benchmark on that side; the rest are left blank. Tied in the first quarter, the model alone puts going for two at +2.56 points, which finding 5 says is the model, not football.

### 10. The answer depends on which seasons train the win-probability model, not on the rates.

With the two rates fit on 2015-2023 only, 1.1% (0.8% to 1.5%) of the 4,094 tries of 2024-2026 (806 games) change recommendation, all close calls (median margin 0.04 points against 0.76 for all tries; 0 of 1,224 counted calls flip). Charged calls: 922 with the production bot, 945 held out, 919 in both. With the win-probability model also held to 2006-2023, 13.0% (11.9% to 14.0%) of recommendations change.

### 11. 2026 team card (regular season): a description of what the model charged, not a ranking.

Most win probability charged per game: NE (2.76, 90% interval 1.33 to 4.40), CAR (2.66, 90% interval 1.34 to 4.15), TEN (2.35, 90% interval 1.10 to 3.64). Least: NO (0.12, 90% interval 0.00 to 0.36), SEA (0.20, 90% interval 0.00 to 0.61), MIN (0.59, 90% interval 0.18 to 1.09). Odd weeks against even weeks of the same season, r = 0.01 (-0.09 to 0.10, 256 team-seasons); one season to the next, r = 0.13 (-0.03 to 0.27, 224 pairs). That is noise, so the card describes what the model charged and does not rank coaches. 7 of 32 teams have a 90% interval that clears the league median this season. The tables below list the ten costliest calls of 2026 by the model, with the benchmark's view of each, and the calls both charge.

**The costliest try calls of 2026 by the model.** Score is the scoring team's score after the touchdown, before the try. Refit range: 5th to 95th percentile of the miss across the refits. Benchmark: the same miss under the smooth benchmark (0.00 means the benchmark says the call was the better one).

| Week | Game | Team | Quarter, clock | Score | Call | Model says | WP points charged | Refit range | Benchmark | Try made |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | LA at DEN | LA | Q1, 4:55 | 6-0 | Kick | Two | 6.54 | 3.56 to 7.40 | 0.00 | yes |
| 6 | NO at NYG | NYG | Q1, 5:14 | 6-0 | Kick | Two | 6.31 | 3.58 to 6.63 | 0.00 | yes |
| 3 | CIN at PIT | PIT | Q1, 0:52 | 13-7 | Kick | Two | 6.19 | 3.95 to 7.12 | 0.00 | yes |
| 10 | CAR at NO | CAR | Q2, 6:43 | 6-0 | Kick | Two | 6.00 | 3.74 to 7.25 | 0.00 | yes |
| 2 | PHI at TEN | TEN | Q1, 4:22 | 6-0 | Kick | Two | 5.95 | 3.44 to 6.85 | 0.00 | yes |
| 12 | DEN at PIT | PIT | Q1, 6:03 | 6-0 | Kick | Two | 5.91 | 3.46 to 6.81 | 0.00 | yes |
| 13 | PHI at ARI | ARI | Q1, 0:59 | 13-7 | Kick | Two | 5.84 | 3.40 to 6.62 | 0.00 | yes |
| 5 | DET at ARI | ARI | Q1, 5:06 | 6-0 | Kick | Two | 5.81 | 3.62 to 6.98 | 0.00 | yes |
| 7 | CIN at BAL | BAL | Q1, 13:36 | 6-0 | Kick | Two | 5.77 | 3.54 to 6.89 | 0.00 | yes |
| 15 | DAL at LA | DAL | Q2, 10:36 | 6-0 | Kick | Two | 5.76 | 3.49 to 7.14 | 0.00 | no |

No 2026 call is charged by both the model and the benchmark.

<p align="center"><img src="team_card.png" width="720" alt="Win-probability points the model charged per game on try calls, this season, with 90% intervals."></p>
<p align="center"><sub>Win-probability points the model charged per game on try calls, this season, with 90% intervals.</sub></p>

## How the bot works

- **Win probability:** study 02's model and code (`nflan/wp.py`): gradient-boosted trees on score, clock, field position, down and distance, timeouts, the second-half kickoff and the pregame spread, monotone in score, trained on 2006-2025 with the same settings. Its out-of-sample test is repeated here: trained through 2023, Brier 0.1494 on 80,613 plays of 2024-25, against 0.1481 for nflfastR on the same plays (nflverse revises its win-probability column now and then, so this can differ a little from study 02's page).
- **After the try:** the other team receives a kickoff and starts at the season's average drive start (study 02's table), first and ten, with the score changed by 0, 1 or 2 and a few seconds off the clock for the kickoff. The try itself is untimed.
- **Kick:** P(make) x WP(+1) + (1 - P(make)) x WP(+0), with P(make) from the extra-point model at 33 yards and the game's roof.
- **Go for two:** P(convert) x WP(+2) + (1 - P(convert)) x WP(+0), with P(convert) the league rate since 2015 (47.8%).
- **Grading:** study 02's rule. A call is charged its gap to the better option only when the gap is 1+ win-probability point and its 5th percentile across the 30 refits is above zero. A clear spot is one where one option is worth 1+ point more and stays ahead in 95% of refits.
- **Benchmark:** the same arithmetic with win probability from a normal final margin, mean today's margin and standard deviation 13.45 x the square root of the share of the game left, a tie counted as half a win. It knows nothing of possession or field goals, which is why it is a check and not a replacement.
- **Team card:** charged points per game, regular season, every game a team played (games without a charged call count as zero), with a 90% interval from resampling the team's games. Repeatability: odd against even weeks and season to season, full seasons 2018-2025, 95% intervals from resampling teams.

**In equations**

- $`\text{WP}_{\text{kick}} = P(\text{make})\cdot \text{WP}(+1) + \big(1 - P(\text{make})\big)\cdot \text{WP}(+0)`$
- $`\text{WP}_{\text{two}} = P(\text{convert})\cdot \text{WP}(+2) + \big(1 - P(\text{convert})\big)\cdot \text{WP}(+0)`$, where $`\text{WP}(+k) = 1 - \text{WP}_{\text{opponent}}(\text{kickoff start, margin} -(d + k))`$
- Go for two when $`P(\text{convert}) > P(\text{make})\,\dfrac{\text{WP}(+1) - \text{WP}(+0)}{\text{WP}(+2) - \text{WP}(+0)}`$. A call is charged $`|\text{WP}_{\text{two}} - \text{WP}_{\text{kick}}|`$ only when that gap is at least 1 point and its 5th percentile across refits is above zero.

## Validation

- Win-probability model: study 02's code and settings; trained through 2023 it scores Brier 0.1494 on 80,613 plays of 2024-25 (nflfastR 0.1481).
- The model's value of the try's points is checked against made and missed tries (finding 4): for extra points the model's value minus the real gap is -1.8 points (-4.5 to +0.9).
- Both success-rate models are fit on 2015-2023 and scored on 2024-2026 with Brier score and log loss against baselines, 95% intervals from resampling games (finding 3); calibration by distance and roof is in `holdout_pat_calibration.csv`.
- A bot built from the training-season rates rescored every 2024-2026 try (finding 10): 1.1% of recommendations change; with the win-probability model also held out, 13.0%.
- Model-form check (findings 5 and 6): every try rescored with a smooth benchmark, and the model's late-game one-point steps compared with real win rates. The model fails it: most of what it charges, the benchmark does not.
- The win-probability model and both rates are refit on 30 resamples of games; a call is charged only when its miss holds in 95% of them. The charged count at 0.5, 1 and 2-point lines and with the refit average as the point estimate are reported.
- The team card is tested for repeatability before it is read: odd vs even weeks r = 0.01, year to year r = 0.13, with 95% intervals from resampling teams.
- Logic tests on made-up data (`tests/test_two_point_decisions.py`) check the try arithmetic against a closed-form model, the break-even rate, the grading rule, the one-try-per-touchdown rule, the extra-point model, the rate tests and the benchmark.

## Limitations

- The main one is finding 5: the win-probability trees step unevenly from one margin to the next at margins that are rare in the data, and the refits share those steps, so the uncertainty rule does not catch them. The grades on this page are the model's, and I do not read them as coaching errors.
- One average offense and kicker: the bot knows the roof but not the team's short-yardage offense, its kicker, the weather or the play it has ready. Teams' two-point rates do not differ measurably, but on 20 to 55 tries a team a real gap of several points would hide.
- Teams choose when to go for two, so the league rate comes from the spots coaches picked (mostly late and behind), not from a random sample of tries.
- The win-probability model is trained through 2025, so tries from 2018-2025 are scored in sample and only 2026 is out of sample.
- Penalties that move the try (a two from the 1, a 48-yard extra point) are scored as standard tries from the usual spots. The extra-point model is poor beyond 42 yards (few kicks), which the bot never uses.
- Overtime tries are left out, the drive start after the kickoff is a season average, and a defensive return of a failed try is not modeled.

## Next steps

- A win-probability model built to be smooth in score (more trees with a smaller learning rate, or a score term fit outside the trees), tested on the late-game steps in finding 6 before it grades a single try.
- Team inputs: a club's own two-point success by play call and its kicker's make rate, shrunk toward the league.
- Overtime tries and the end of the first half.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.two_point_decisions
```
Code: [`projects/two_point_decisions.py`](../../projects/two_point_decisions.py), using [`nflan/wp.py`](../../nflan/wp.py) and [`nflan/fourth.py`](../../nflan/fourth.py)

## Files in this folder

| File | What it holds |
|---|---|
| [`tries_scored.parquet`](tries_scored.parquet) | Every try after a touchdown since 2018 with WP for each option, the margin, its refit standard error, the charge and the benchmark's margin |
| [`costliest_calls_current_season.csv`](costliest_calls_current_season.csv) | The current season's ten costliest charged calls by the model, with the benchmark's view |
| [`team_card.csv`](team_card.csv) | WP points lost per game by team and season, with 90% intervals |
| [`compliance_by_season.csv`](compliance_by_season.csv) | Clear go-for-two and clear kick spots by season and how often teams went for two, with Wilson intervals |
| [`call_sheet.csv`](call_sheet.csv) | The call sheet: go-for-two margin by score and minutes left, with the refit range and the benchmark's margin |
| [`rates_by_season.csv`](rates_by_season.csv) | Two-point and extra-point success by season with Wilson intervals |
| [`two_point_by_team.csv`](two_point_by_team.csv) | Two-point tries and conversions by team over the full seasons graded |
| [`holdout_pat_calibration.csv`](holdout_pat_calibration.csv) | Held-out extra points: predicted against made by distance and roof, with counts |
| [`holdout_tries.parquet`](holdout_tries.parquet) | Every test-season try with the production and the training-seasons-only recommendation |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 15 Third Downs and the Red Zone](../15-third-down-luck/) &nbsp;|&nbsp; [17 Short Yardage →](../17-short-yardage/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Two-Point Decisions*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/16-two-point-decisions</sub>
