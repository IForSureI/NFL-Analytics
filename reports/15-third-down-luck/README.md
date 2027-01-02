<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 14 Explosive Plays](../14-explosive-plays/) &nbsp;|&nbsp; [16 Two-Point Decisions →](../16-two-point-decisions/)</sub>

# 15 Third Downs and the Red Zone
### Third downs over expected are about half skill, red-zone TD rate is mostly luck

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2006-2026](https://img.shields.io/badge/seasons-2006--2026-1d2433) ![method: logistic model](https://img.shields.io/badge/method-logistic%20model-c2410c) ![method: calibration](https://img.shields.io/badge/method-calibration-c2410c) ![method: split-half reliability](https://img.shields.io/badge/method-split--half%20reliability-c2410c) ![method: empirical Bayes](https://img.shields.io/badge/method-empirical%20Bayes-c2410c) ![method: out-of-sample test](https://img.shields.io/badge/method-out--of--sample%20test-c2410c) ![method: franchise bootstrap](https://img.shields.io/badge/method-franchise%20bootstrap-c2410c)

**TL;DR**

- Third downs over expected are about half skill: a team's split-half r is 0.32 (95% interval 0.25 to 0.37) and year to year 0.39, so a full season is 50% signal; red-zone TD rate over expected is mostly luck (split-half 0.15, a full season 27% signal), so my prior that both are mostly luck held for the red zone and failed for third downs.
- A first-half third-down edge is not a bill that comes due: with early-down offense held fixed it predicts the second half's third downs and EPA per play, and with point differential held fixed each +5 conversions per 100 attempts goes with +1.9 points of second-half win % (+0.3 to +3.4); the red-zone edge predicts nothing.
- 2026 through Week 16: BUF, CIN, DAL, SF are running furthest above expectation and most likely to fall back; regressed, their edges shrink from +3.1 to +4.2 points a game to +1.1 to +1.4, with intervals that reach zero.

<p align="center"><img src="repeatability.png" width="720" alt="Within-season (split-half) and year-to-year correlation of each third-down and red-zone number, with 95% intervals resampling franchises."></p>
<p align="center"><sub>Within-season (split-half) and year-to-year correlation of each third-down and red-zone number, with 95% intervals resampling franchises.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Third-down model Brier, held out: full / yards to go only / league rate | **0.2122 / 0.2132 / 0.2404** |
| Third downs over expected: split-half r (95% interval) | **0.32 (0.25 to 0.37)** |
| Third downs over expected: year-to-year r | **0.39 (0.30 to 0.47)** |
| Red-zone TD rate over expected: split-half r | **0.15 (0.09 to 0.21)** |
| Red-zone TD rate over expected: year-to-year r | **0.18 (0.10 to 0.25)** |
| Games to half signal: third downs / red zone | **17 / 47** |
| Signal in a full season: third downs / red zone | **50% / 27%** |
| Value: third-down conversion (EPA) / red-zone TD over other trips (points) | **2.55 / 4.88** |

## Why it matters for a club

- **Pro scouting:** when an opponent's third-down rate is high, check it against expectation; about half of a season's edge is real, so prepare for a good third-down offense, but a red-zone touchdown streak is mostly bounces and should not change the goal-line plan by itself.
- **Coaches' self-scout:** a red-zone slump over a few games says little about the red-zone package; third downs over expected say more, and early-down efficiency (which sets the distance) says the most.
- **Front office evaluation:** at midseason, regress a team's record for its red-zone results before judging the roster or the staff; a third-down edge carries into the second half and should be credited, not discounted as luck.

## The question

**Is beating expectation on third downs and in the red zone a skill a team keeps, or luck that fades?**

A team that converts more third downs, or scores touchdowns on more of its red-zone trips, than its situations predict looks efficient. Is that a trait it keeps, or a run of bounces that fades? Before looking, I expected both to be mostly luck: to repeat weakly, to regress hard, and to fade in the second half of a season. My 2026 weekly database found third downs over expected repeat weakly between halves of a season (2022-25) and red-zone TD rate barely; here I rebuild both from scratch on 640 team-seasons with better expectations. The result: my prior that both are mostly luck held for the red zone and failed for third downs.

**Inspired by:** Brett Kollmann, [Not all sacks are created equal.](https://www.youtube.com/watch?v=o6q1dd0mI8Q), and Michael MacKelvie, [We Measured "Luck" in the NFL. It's a BIG deal.](https://www.youtube.com/watch?v=Zfin10hS0YM). Study 13 in this portfolio flagged red-zone TD rate allowed as close to noise; this study asks the same of the offense and of third downs.  

## Data

nflverse play-by-play, regular seasons 2006-2025 (135,306 third downs, 32,642 red-zone trips, 10,398 team-games) and 2026 through Week 16, with nflfastR EPA and drive fields, via [nflverse](https://github.com/nflverse/nflverse-data), pulled 2027-01-02. The 2026 season is left out of every estimate and used only for the current-season table.

## Results

### 1. The third-down expectation is calibrated out of sample, and the extra context beats yards to go alone by a little.

Fit on 2018-2023 (40,289 third downs) and scored on 13,629 in 2024-2025, the full model (yards to go, field position, score, quarter, the clock and the offense's early-down pass rate so far that season) has a Brier score of 0.2122, against 0.2132 for yards to go alone and 0.2404 for the league rate (skill 11.7% over the league rate). The gain over yards to go alone is -0.00098 (95% interval -0.00142 to -0.00053, resampling games): real but small, because distance carries most of the information. Calibration slope 0.99 (1 is perfect); no decile is off by more than 2.2 points. In a neutral spot the model gives 3rd-and-1 73%, 3rd-and-5 46% and 3rd-and-10 32%.

<p align="center"><img src="third_down_calibration.png" width="720" alt="Third-down model on the held-out seasons: predicted against observed by decile, with the yards-to-go-only baseline."></p>
<p align="center"><sub>Third-down model on the held-out seasons: predicted against observed by decile, with the yards-to-go-only baseline.</sub></p>

### 2. Red-zone touchdown chances fall from 90% at the 1 to 50% at the 20, and a touchdown is worth about 4.9 points over the other ways a trip ends.

The start-yard-line model beats the league rate out of sample by a Brier skill of 0.041 (3,513 trips in 2024-2025); its largest calibration gap in five bins is 2.2 points. A touchdown trip yields 6.94 points and any other trip 2.06. A third-down conversion is worth 2.55 expected points over a failure. These two prices turn each team's rates into points per game.

<p align="center"><img src="red_zone_start.png" width="720" alt="Red-zone touchdown rate by the trip's start yard line, observed and modeled."></p>
<p align="center"><sub>Red-zone touchdown rate by the trip's start yard line, observed and modeled.</sub></p>

### 3. Third downs over expected are about half skill after a full season.

Split into random halves of each season, a team's third downs over expected correlate at r = 0.32 (0.25 to 0.37); odd vs even weeks give 0.33. On 2022-25 alone, odd vs even weeks give 0.35 (0.21 to 0.48, 128 team-seasons), which reproduces the weekly database's number. Season to season it repeats at 0.39 (0.30 to 0.47). That makes it half signal after 17 games (13 to 24) of typical volume (222 attempts), so a full 17-game season is 50% signal. The spread of true team levels is about 3.0 conversions per 100 attempts. The raw conversion rate repeats more (split-half r = 0.39 (0.32 to 0.45)) because it also carries how much distance a team faces, which is mostly its early-down offense.

### 4. Red-zone TD rate over expected is mostly luck.

Split-half r = 0.15 (0.09 to 0.21) and year to year 0.18 (0.10 to 0.25); it takes 47 games (30 to 77) to be half signal, so a full season is 27% signal. On 2022-25 odd vs even weeks it is 0.07 (-0.10 to 0.25): the weekly database's near-zero number came from a small sample, and over twenty seasons the true figure is small but above zero. On defense, within a season, third downs over expected allowed repeat at 0.13 (0.07 to 0.17) and red-zone TD rate over expected allowed at 0.06 (-0.01 to 0.11), both closer to noise than the offense's numbers; year to year, red-zone TD rate over expected allowed repeats at 0.21 (0.09 to 0.31).

### 5. Third-down skill is not just a good offense in disguise; red-zone results add nothing beyond the offense.

Predicting a team's third downs over expected in games 9 on from games 1-8, first-half third downs over expected carry a coefficient of +0.23 (+0.15 to +0.31) with first-half early-down EPA per play held fixed (640 team-seasons, intervals resampling franchises). Out of sample (fit 2006-2017, tested 2018-2025), adding them lifts R² from 0.162 to 0.205. For the red zone the same step moves R² from 0.098 to 0.096.

<p align="center"><img src="halves.png" width="720" alt="First 8 games against the rest of the season, third downs and red zone over expected."></p>
<p align="center"><sub>First 8 games against the rest of the season, third downs and red zone over expected.</sub></p>

### 6. Regressing by empirical Bayes beats the raw number out of sample; for the red zone it does no better than assuming every team is average.

With k fit on 2006-2017 (k = 203 third downs and 127 red-zone trips), forecasting games 9 on from games 1-8 in 2018-2025 (256 team-seasons): for third downs the regressed forecast changes the mean squared error, against the raw first-half number, by -0.0013 (-0.0018 to -0.0008) and against zero by -0.0003 (-0.0005 to -0.0001); the slope actually seen is 0.32 (0.21 to 0.43) against the 0.33 the model predicts. For the red zone: -0.0075 (-0.0095 to -0.0055) against raw and -0.0002 (-0.0005 to +0.0001) against zero, slope 0.14 against 0.17 predicted.

### 7. A first-half third-down edge does not cost second-half wins; with point differential held fixed, it is followed by more of them.

With first-half early-down EPA per play held fixed, each +0.05 of first-half third downs over expected (5 conversions per 100 attempts) goes with +0.021 second-half offense EPA per play (+0.014 to +0.027); red-zone over expected gives -0.001 (-0.052 to +0.051) per unit. Out of sample, second-half EPA per play R² goes from 0.251 to 0.305. For second-half win %, with first-half point differential held fixed, the same +0.05 goes with +1.9 points of win % (+0.3 to +3.4) and red-zone over expected with +0.07 (-0.08 to +0.21) per unit; out-of-sample R² 0.170 to 0.180. The raw correlation between a first-half third-down edge and the change in win % is -0.09 (-0.16 to -0.03): the fade a reader sees is ordinary regression of a good first-half record, not a third-down bill coming due.

### 8. 2026 through Week 16: BUF, CIN, DAL and SF are the most likely to fall back.

These are the teams whose third-down and red-zone results so far sit above expectation with a 95% interval clear of zero (listed alphabetically, not ranked). With 15 games played, a team's third downs over expected are 43-49% signal and its red-zone rate 18-29%. **BUF** (15 games): +3.5 points a game against expected so far (95% interval +0.4 to +6.5); third downs 86 of 178 (48% against 41% expected), red zone 38 touchdowns on 57 trips (67% against 60%). Regressed, +1.3 a game (-0.5 to +3.2), so expect about 2.1 points a game less from these two phases, about 0.12 wins over the last 2 games; **CIN** (15 games): +3.1 points a game against expected so far (95% interval +0.0 to +6.2); third downs 84 of 175 (48% against 43% expected), red zone 38 touchdowns on 57 trips (67% against 58%). Regressed, +1.1 a game (-0.7 to +3.0), so expect about 2.0 points a game less from these two phases, about 0.11 wins over the last 2 games; **DAL** (15 games): +3.8 points a game against expected so far (95% interval +0.6 to +7.0); third downs 88 of 189 (47% against 43% expected), red zone 44 touchdowns on 60 trips (73% against 60%). Regressed, +1.3 a game (-0.6 to +3.2), so expect about 2.5 points a game less from these two phases, about 0.14 wins over the last 2 games; **SF** (15 games): +4.2 points a game against expected so far (95% interval +1.1 to +7.2); third downs 85 of 170 (50% against 45% expected), red zone 40 touchdowns on 54 trips (74% against 59%). Regressed, +1.4 a game (-0.4 to +3.1), so expect about 2.8 points a game less from these two phases, about 0.15 wins over the last 2 games. At the other end, **ARI** (15 games): -3.9 points a game against expected so far (95% interval -6.9 to -0.8); third downs 77 of 208 (37% against 43% expected), red zone 21 touchdowns on 46 trips (46% against 58%). Regressed, -1.4 a game (-3.2 to +0.4), so expect about 2.5 points a game more from these two phases, about 0.14 wins over the last 2 games; **NYJ** (15 games): -3.4 points a game against expected so far (95% interval -6.4 to -0.3); third downs 70 of 188 (37% against 41% expected), red zone 23 touchdowns on 51 trips (45% against 58%). Regressed, -1.1 a game (-2.9 to +0.7), so expect about 2.3 points a game more from these two phases, about 0.13 wins over the last 2 games; **PIT** (15 games): -3.1 points a game against expected so far (95% interval -6.0 to -0.2); third downs 74 of 201 (37% against 39% expected), red zone 16 touchdowns on 40 trips (40% against 58%). Regressed, -0.8 a game (-2.6 to +0.9), so expect about 2.3 points a game more from these two phases, about 0.12 wins over the last 2 games. No team's regressed third-down rate has a 95% interval clear of zero. Wins use 0.0276 wins per point of margin per game, measured on the same team-season halves. `teams_2026.csv` has every team.

<p align="center"><img src="teams_2026.png" width="720" alt="Every team this season: third-down and red-zone points over expected per game so far and regressed, with 95% intervals, alphabetical."></p>
<p align="center"><sub>Every team this season: third-down and red-zone points over expected per game so far and regressed, with 95% intervals, alphabetical.</sub></p>

## Method

- **Third downs.** Every third-down run or dropback with an EPA value (two-point tries and penalty no-plays out). A conversion is a first down (including one by penalty on the play) or an offensive touchdown on the play. The model is a logistic regression on log yards to go, flags for 3rd-and-1, 3rd-and-2 and 15 or more, yards beyond 10, goal to go, distance from the end zone, inside the 5, backed up inside the own 10, score margin (capped at 24) and its size, quarter, the fourth quarter times the margin, the last two minutes of a half, and the offense's early-down dropback rate over its earlier games that season (the league rate before its first game), so nothing in it uses the play's own outcome. It is tested on 2024-2025 after fitting on 2018-2023; the team numbers use a refit on 2018-2025.
- **Red-zone trips.** A trip is a drive with a scrimmage snap at the opponent's 20 or closer; its start is the yard line of the first such snap, and it counts as a touchdown when the drive ends in one. Expected touchdown chance is a logistic curve in the start yard line and its log, fit and tested the same way.
- **Over expected.** A team's conversions minus the sum of its expected chances, divided by attempts (trips for the red zone). Every season is centred on its league mean before any correlation, so a league-wide drift is not counted as a team trait. The team edges in the 2026 table are centred the same way, so they can differ slightly from a team's raw rate minus its expected rate. The over-expected values in the out-of-sample and empirical-Bayes tests come from the third-down model refit on all seasons, test seasons included; with about 17 league-level coefficients and every season centred, that leak is small, but it is there.
- **Repeatability.** Split-half r is the mean over 100 random splits of each team-season's games into halves; odd vs even weeks are a check. Year to year is a full season against the next. Intervals resample whole franchises (500 draws over 20 splits for split-half r, 1,000 for the rest).
- **Regression toward the mean.** From a split-half r on halves of n trials, k = n(1 - r)/r, and a sample of n trials is n/(n + k) signal. The regressed estimate is that share of the observed edge; its interval comes from a normal prior whose spread is the true-level variance implied by the split-half r.
- **First half against second half.** A team's first 8 games against the rest of its season; models are fit on 2006-2017 and scored on 2018-2025, with coefficients and intervals from all seasons resampling franchises.
- **Points.** Third downs over expected times attempts per game times 2.55 EPA, plus red-zone over expected times trips per game times 4.88 points.

**In equations**

- $`P(\text{convert}) = \sigma(\beta^\top x)`$, $`x`$ = distance, field position, score, quarter, clock, pass rate; $`\text{over expected} = \frac{1}{n}\sum_i (y_i - \hat p_i)`$.
- From a split-half $`r`$ on halves of $`n_h`$ attempts, $`k = n_h\,\dfrac{1 - r}{r}`$; after $`n`$ attempts the regressed edge is $`\dfrac{n}{n + k}\,x`$.
- Interval on the true edge: $`\pm 1.96\,\sqrt{\tau^2 \left(1 - \tfrac{n}{n + k}\right)}`$, with $`\tau^2 = r \cdot \mathrm{Var}(\text{half})`$.

## Validation

- Third-down model fit on 2018-2023 and scored on 13,629 third downs in 2024-2025: Brier 0.2122, log loss 0.6105 (yards to go only 0.6126, league rate 0.6739); calibration intercept -0.021, slope 0.988.
- Red-zone model fit on 2018-2023, scored on 3,513 trips in 2024-2025: Brier 0.2332 against 0.2433 for the league rate.
- Random game splits and odd vs even weeks agree: third downs 0.32 vs 0.33, red zone 0.15 vs 0.13. The 2022-25 odd vs even numbers (0.35 and 0.07) reproduce my weekly database's.
- Signal share from a second route: the season-level spread of third downs over expected is 4.4 per 100 against 3.2 from chance alone, 47% signal; red zone 7.9 against 6.9, 24%. Both match the split-half figures.
- Empirical Bayes tested out of sample: k fit on 2006-2017, used on 2018-2025 (256 team-seasons) to forecast games 9 on; the slope seen (0.32 third downs, 0.14 red zone) against the reliability predicted (0.33 and 0.17).
- Logic tests on made-up data (`tests/test_third_down_luck.py`) check that the split-half engine recovers a known reliability and finds none in pure noise, that splits keep games whole, that the regressed estimate and its interval follow k, that the Brier and calibration helpers score a known model correctly, and that the saved findings are consistent with each other.

## Limitations

- The third-down model has no opponent term, so a team that faced good third-down defenses looks a little worse than it is; the defense side shows that term would be small.
- The pass-rate input is the offense's early-down dropback rate, a choice that partly reflects talent; dropping it (yards to go only) barely changes the repeatability (0.31 (0.24 to 0.36)).
- Red-zone expectation uses only where the trip starts, not down and distance at that snap, so a trip that starts on 3rd-and-goal from the 8 counts like a 1st-and-10 at the 8.
- Points per conversion and per red-zone touchdown are league averages; a conversion at midfield and one at the goal line are not worth the same.
- The 2026 table comes only from play-by-play through Week 16. It does not adjust for injuries, quarterback changes or the rest of each team's schedule.
- nflverse revises past play-by-play now and then, which can move these numbers slightly.

## Next steps

- Add an opponent term to the third-down model (the defense's third downs over expected allowed, regressed) and a red-zone expectation by down and distance at each snap.
- Split third downs by pass and run and by distance band to see where the repeatable part lives.
- Price a conversion by its own EPA swing instead of the league average, and carry the regressed edges into a weekly win projection.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.third_down_luck
```
Code: [`projects/third_down_luck.py`](../../projects/third_down_luck.py)

## Files in this folder

| File | What it holds |
|---|---|
| [`stability.csv`](stability.csv) | Every number: split-half r (random and odd/even, all seasons and 2022-25), year-to-year r, k in attempts and games, full-season signal share |
| [`team_seasons.csv`](team_seasons.csv) | Every team-season 2006-2025: third downs and red zone over expected and raw, offense and defense, with volumes |
| [`team_games.csv`](team_games.csv) | Every team-game: third-down attempts, conversions and expected; red-zone trips, touchdowns and expected; EPA; result |
| [`halves.csv`](halves.csv) | Every team-season split into games 1-8 and the rest: the over-expected numbers, EPA per play and win % |
| [`third_down_calibration.csv`](third_down_calibration.csv) | Held-out calibration by decile, full model and yards to go only |
| [`red_zone_calibration.csv`](red_zone_calibration.csv) | Held-out red-zone calibration in five bins |
| [`red_zone_by_start.csv`](red_zone_by_start.csv) | Trips, touchdown rate and modeled chance by start yard line |
| [`teams_<season>.csv`](teams_2026.csv) | The season in progress: every team's observed and regressed third-down and red-zone edges with intervals, in points per game |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 14 Explosive Plays](../14-explosive-plays/) &nbsp;|&nbsp; [16 Two-Point Decisions →](../16-two-point-decisions/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Third Downs and the Red Zone*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/15-third-down-luck</sub>
