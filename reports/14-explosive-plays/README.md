<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 13 Metric Stability Atlas](../13-metric-stability-atlas/) &nbsp;|&nbsp; [15 Third Downs and the Red Zone →](../15-third-down-luck/)</sub>

# 14 Explosive Plays
### 28% of the gap between teams, partly a skill, and no help forecasting next season

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2018-2026](https://img.shields.io/badge/seasons-2018--2026-1d2433) ![method: play-by-play](https://img.shields.io/badge/method-play--by--play-c2410c) ![method: split-half reliability](https://img.shields.io/badge/method-split--half%20reliability-c2410c) ![method: year-to-year stability](https://img.shields.io/badge/method-year--to--year%20stability-c2410c) ![method: variance decomposition](https://img.shields.io/badge/method-variance%20decomposition-c2410c) ![method: out-of-sample test](https://img.shields.io/badge/method-out--of--sample%20test-c2410c) ![method: team bootstrap](https://img.shields.io/badge/method-team%20bootstrap-c2410c)

**TL;DR**

- Explosive plays (a run of 10+ or a dropback of 20+ yards) are 9% of plays but carry 28% of the differences in net EPA per play between teams (95% interval 25% to 32%); one more explosive play a game than the opponent is worth 1.44 points of margin (1.24 to 1.71).
- The rate is partly a skill: season to season it repeats at r = 0.28 on offense (EPA on the other plays 0.42; gap -0.13, 95% interval -0.32 to +0.05) and 0.30 on defense (0.23), so my bet that it is mostly luck failed.
- The forecasting half of my bet held: out of sample (fit 2018-2022, tested 2023-2025), adding explosive rate to EPA per play changes next season's offense R² by 0.000 (95% interval -0.074 to +0.016) and net R² by +0.007, so it adds nothing a club can use.

<p align="center"><img src="value_share.png" width="720" alt="Share of the differences between teams in EPA per play and point differential that explosive plays carry, with 95% intervals."></p>
<p align="center"><sub>Share of the differences between teams in EPA per play and point differential that explosive plays carry, with 95% intervals.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Share of plays that are explosive | **9.2%** |
| Share of net EPA/play differences carried by explosive plays (95% interval) | **28% (25% to 32%)** |
| Points of margin per game per net explosive play per game | **1.44 (1.24 to 1.71)** |
| Offense year-to-year r: explosive rate / EPA on other plays | **0.28 / 0.42** |
| Defense year-to-year r: explosive rate allowed / EPA on other plays | **0.30 / 0.23** |
| Explosive rate beyond efficiency, year-to-year r (offense / defense) | **0.24 / 0.26** |
| Next-season offense R² out of sample: EPA / EPA + explosive rate | **0.188 / 0.188** |
| Next-season net R² out of sample: EPA / EPA + explosive rate | **0.117 / 0.124** |

## Why it matters for a club

- **Offensive coordinator and game planning:** explosive plays carry a real share of the gap between offenses, but a team's explosive rate carries over only partly, so the weekly plan should be built on efficiency on the other plays and treat a hot or cold month of big plays as mostly sample. An explosive run game allowed by an opponent is a steadier target than explosive passes allowed, which are close to noise within a season.
- **Pro personnel and free agency:** the size of each big play does not repeat and the rate only partly does, so one season of long gains deserves heavy regression before it is paid for; the part of explosiveness that repeats beyond efficiency is the part worth scouting on film. This study is team-level, so for a single player it is a prior until the player version is built.
- **Pro scouting and advance reports:** describe an opponent's big-play profile, but forecast it with its EPA per play; out of sample, explosive rate adds nothing to EPA per play for next season or the rest of this one.
- **Front office:** a net explosive play a game is worth real margin (the key numbers above), but a one-season jump in big plays that is not backed by better efficiency on the other plays is the kind of improvement that tends to fade.

## The question

**Are explosive plays a skill or luck, and what is one worth?**

Coaches call explosive plays the thing that decides games, and analysts often call them noise. I asked three questions before looking at the results. Is a team's explosive-play rate, on offense and allowed on defense, as repeatable as its EPA per play on the other plays? How much of a team's net EPA and point differential comes from explosive plays? And does explosive rate predict next season's EPA per play beyond EPA itself, out of sample? My bet going in: explosive plays carry a large share of the margin, but the rate is mostly luck, so it repeats less than the other plays and adds nothing to a forecast once EPA is known. The forecasting half held; the luck half did not.

**Inspired by:** the explosive-play view in my [2026 weekly database](../2026-weekly-database/), and the offense-versus-defense stability question in [study 13](../13-metric-stability-atlas/).  

## Data

nflverse play-by-play, regular seasons 2018-2025 (263,857 runs and dropbacks, 24,362 of them explosive, 2,127 games, 256 team-seasons; nflfastR EPA), plus 2026 through Week 13 for the current-season table only (pulled 2026-12-08), via [nflverse](https://github.com/nflverse/nflverse-data). An explosive play is a designed run of 10+ yards or a dropback (pass, sack or scramble) of 20+ yards.

## Results

### 1. Explosive plays are 9% of plays and carry 28% of the differences in net EPA per play between teams.

An explosive play averages +1.66 EPA and every other play -0.155; explosive plays hold 38% of all positive EPA, and a team averages 5.7 of them a game. Splitting each team-season's EPA per play into the part from explosive plays and the part from the rest (seasons centred), the explosive part carries 28% of the variance of offense EPA per play (95% interval 24% to 30%), 26% of defense EPA per play allowed (22% to 29%) and 28% of net EPA per play (25% to 32%). The two parts move together (r = 0.47): teams that win the other plays also tend to win the big ones.

### 2. One more explosive play per game than the opponent is worth about 1.4 points of margin per game.

Holding EPA per play on the other plays fixed, each net explosive play per game goes with 1.44 points of point differential per game (95% interval 1.24 to 1.71); +0.10 of net EPA per play on the other plays goes with 5.2 (4.9 to 5.6). Teams spread 1.38 net explosive plays a game apart (one standard deviation, about 2.0 points) and 0.085 EPA per play apart on the other plays (about 4.5 points). Of the point differential the two parts explain (R² = 0.95), explosive plays carry 27% (Pratt split: 0.26 of 0.95, 95% interval 0.23 to 0.29).

### 3. On offense, explosive rate repeats, but less than efficiency on the other plays, and the gap is not clear of zero.

Offense explosive rate has split-half r = 0.46 (0.37 to 0.52) and is half signal after 9.6 games (7.6 to 13.9); EPA per play on the other plays has 0.54 (0.47 to 0.63), half signal after 7.0 games (4.9 to 9.3). Season to season, explosive rate repeats at r = 0.28 (0.15 to 0.39) and the other plays at 0.42 (0.24 to 0.55); on the same 224 pairs the gap is -0.13 (95% interval -0.32 to +0.05). Explosive dropbacks repeat at 0.26 (0.09 to 0.40) and explosive runs at 0.28 (0.14 to 0.39). Study 13, on 2006-2025 with its own play filter, found offense explosive rate at split-half r = 0.42 and year-to-year 0.23, and defense at 0.33 and 0.34, the same picture over twenty seasons.

**Repeatability, offense and defense.** k = games of typical volume until the number is half signal; intervals resample teams.

| Side | Number | Split-half r (95% interval) | Games to half signal | Year-to-year r (95% interval) |
|---|---|---|---|---|
| Offense | EPA/play (all plays) | 0.61 (0.54 to 0.65) | 5.4 (4.5 to 7.2) | 0.42 (0.26 to 0.54) |
| Offense | EPA/play on non-explosive plays | 0.54 (0.47 to 0.63) | 7.0 (4.9 to 9.3) | 0.42 (0.24 to 0.55) |
| Offense | Explosive-play rate | 0.46 (0.37 to 0.52) | 9.6 (7.6 to 13.9) | 0.28 (0.15 to 0.39) |
| Offense | Explosive rate, dropbacks (20+) | 0.35 (0.24 to 0.42) | 15.6 (11.3 to 26.0) | 0.26 (0.09 to 0.40) |
| Offense | Explosive rate, designed runs (10+) | 0.28 (0.15 to 0.38) | 21.5 (13.6 to 47.5) | 0.28 (0.14 to 0.39) |
| Offense | EPA per explosive play | 0.13 (0.06 to 0.23) | 54.4 (28.6 to 136) | 0.19 (0.06 to 0.29) |
| Defense | EPA/play (all plays) | 0.38 (0.33 to 0.44) | 13.8 (10.5 to 17.3) | 0.27 (0.12 to 0.39) |
| Defense | EPA/play on non-explosive plays | 0.35 (0.28 to 0.42) | 15.4 (11.4 to 21.4) | 0.23 (0.08 to 0.37) |
| Defense | Explosive-play rate | 0.30 (0.20 to 0.39) | 19.3 (13.1 to 32.6) | 0.30 (0.15 to 0.41) |
| Defense | Explosive rate, dropbacks (20+) | 0.16 (0.05 to 0.23) | 43.3 (28.1 to 153) | 0.18 (-0.01 to 0.34) |
| Defense | Explosive rate, designed runs (10+) | 0.31 (0.21 to 0.39) | 18.6 (12.9 to 30.8) | 0.35 (0.22 to 0.46) |
| Defense | EPA per explosive play | 0.13 (0.05 to 0.20) | 56.7 (33.0 to 154) | 0.29 (0.12 to 0.44) |

<p align="center"><img src="repeatability.png" width="720" alt="Split-half and year-to-year r for explosive rate, EPA on the other plays and their parts, offense and defense, with 95% intervals."></p>
<p align="center"><sub>Split-half and year-to-year r for explosive rate, EPA on the other plays and their parts, offense and defense, with 95% intervals.</sub></p>

### 4. On defense, explosive plays allowed repeat about as well as the other plays; explosive passes allowed are close to noise within a season.

Defense explosive rate allowed has split-half r = 0.30 (0.20 to 0.39) and repeats season to season at 0.30 (0.15 to 0.41); EPA per play allowed on the other plays has 0.35 (0.28 to 0.42) and 0.23 (0.08 to 0.37), a gap of +0.07 (-0.12 to +0.28). Within a season, explosive passes allowed are half signal only after 43.3 games (28.1 to 153); explosive runs allowed after 18.6 games (12.9 to 30.8), and they repeat into the next season at 0.35 (0.22 to 0.46).

### 5. The part of explosiveness that efficiency does not explain still repeats, but the size of each explosive play does not.

Explosive rate and EPA per play on the other plays are related (r = 0.41 on offense, 0.33 on defense). The part of explosive rate left after taking out what the other plays predict repeats season to season at r = 0.24 (0.11 to 0.34) on offense and 0.26 (0.10 to 0.38) on defense, so big-play ability is partly its own trait, not only a sign of a good offense. EPA per explosive play (how big the big plays are) has split-half r = 0.13 (0.06 to 0.23) on offense and 0.13 (0.05 to 0.20) on defense: close to noise.

### 6. Out of sample, explosive rate adds nothing to next season's EPA per play.

Fit on season pairs inside 2018-2022 and tested on outcomes in 2023-2025 (96 team-seasons), this season's EPA per play explains 18.8% of next season's offense EPA per play; adding explosive rate changes that by 0.000 (95% interval -0.074 to +0.016). For defense, EPA per play allowed explains none of it (R² -0.001) and explosive rate adds 0.000 (95% interval -0.056 to +0.017); for net EPA per play, 11.7% and +0.007 (95% interval -0.058 to +0.039). Replacing EPA with its two parts (EPA on the other plays plus explosive rate) changes offense R² by +0.009 (95% interval -0.068 to +0.036). Within a season, the first 8 games' explosive rate adds +0.003 (95% interval -0.034 to +0.025) to the first 8 games' EPA per play at predicting offense EPA per play over games 9 on. In the training seasons, explosive rate's coefficient next to EPA per play is +0.04 (95% interval -1.11 to +1.17).

<p align="center"><img src="out_of_sample.png" width="720" alt="Change in out-of-sample R² from adding explosive rate to EPA per play, next season and rest of season."></p>
<p align="center"><sub>Change in out-of-sample R² from adding explosive rate to EPA per play, next season and rest of season.</sub></p>

### 7. 2026 through Week 13: the explosive-rate leaders are DET, SF, BUF, and 55% of a typical offense's gap from average is signal so far.

The league rate is 8.78% of plays. The top three offenses by regressed explosive rate: DET 11.6% (regressed 10.4%); SF 11.4% (regressed 10.2%); BUF 11.2% (regressed 10.1%). For the median team, 55% of its distance from average in offense explosive rate is signal so far (63% for EPA per play on the other plays), and 38% on defense. `teams_2026.csv` has every team, raw and regressed.

<p align="center"><img src="offenses_2026.png" width="720" alt="2026 offenses: explosive-play rate against EPA per play on the other plays."></p>
<p align="center"><sub>2026 offenses: explosive-play rate against EPA per play on the other plays.</sub></p>

## Method

- **Plays and the definition.** Regular-season runs and dropbacks with an EPA and a down, two-point tries left out. A dropback is nflfastR's `qb_dropback` (passes, sacks and scrambles); everything else is a designed run. An explosive play is a designed run of 10+ yards or a dropback (pass, sack or scramble) of 20+ yards, the cut-offs used in the weekly database. Yards are `yards_gained`, so a sack is never explosive and a 20-yard scramble is. Teams are franchises (OAK to LV). EPA is nflfastR's expected points added.
- **Repeatability.** Split-half: each team-season's games are shuffled into two halves 200 times and the halves correlated across teams with each season's league mean taken out; the regression constant k (the plays at which a number is half signal) comes from r = n / (n + k), turned into games with the median plays per game. Year to year: a full season against the same franchise's next season, seasons centred. The engine is the one built for [study 13](../13-metric-stability-atlas/). EPA on non-explosive plays is total EPA on those plays over their count.
- **Value.** EPA per play = (EPA on explosive plays + EPA on the other plays) / all plays, so the two parts add up exactly. The share of the variance across team-seasons each part carries is cov(part, total) / var(total), which sums to one. Point differential per game is regressed on the two net parts (Pratt's split of R², which sums to R²), and on net explosive plays per game and net EPA per play on the other plays for the points per explosive play.
- **Prediction.** Each team-season's numbers (seasons centred) against the same franchise's EPA per play the next season. Training pairs have both seasons inside 2018-2022; test pairs have the outcome season in 2023-2025. The gain is the change in out-of-sample R² (scored against the training mean) from adding explosive rate to EPA per play. A within-season version uses games 1-8 against games 9 on, same split of seasons.
- **Intervals.** Every interval resamples whole franchises (1,000 draws), so a team's seasons are not treated as independent. For the out-of-sample gain, each draw resamples the training teams and the test teams and refits both models.

**In equations**

- $`\text{EPA/play} = \dfrac{\sum_{\text{explosive}} \text{EPA}}{N} + \dfrac{\sum_{\text{other}} \text{EPA}}{N}`$; share carried by explosive plays $`= \dfrac{\operatorname{cov}(x_{\text{expl}}, x_{\text{total}})}{\operatorname{var}(x_{\text{total}})}`$.
- $`\text{margin per game} = \alpha + \beta_1\,\text{net explosive plays per game} + \beta_2\,\text{net EPA/play on other plays} + \varepsilon`$.
- $`\Delta R^2_{\text{oos}} = R^2_{\text{test}}(\text{EPA} + \text{explosive rate}) - R^2_{\text{test}}(\text{EPA})`$, fit on 2018-2022, scored on 2023-2025 outcomes.

## Validation

- Four other cut-offs (run 12+ and dropback 25+, run 15+ and dropback 25+, any play 20+, any play 15+): offense explosive rate repeats less than offense EPA on the other plays under 5 of 5 definitions and defense under 2 of 5; the share of net EPA differences carried by explosive plays runs 22% to 28%; the out-of-sample gain for offense runs -0.020 to 0.000, and no definition gives an interval above zero.
- Leaving out each outcome season in turn (2018-2025, fit on the rest), next-season offense R² is 0.169 from EPA and 0.168 with explosive rate added; net 0.176 and 0.179. This version lets later seasons predict earlier ones, so it is a check, not the test.
- Within a season, the same test from games 1-8 to games 9 on (96 test team-seasons): offense gain +0.003 (-0.034 to +0.025), defense +0.007 (-0.065 to +0.055).
- Random game splits and the odd vs even week split agree: offense explosive rate 0.46 vs 0.47, defense 0.30 vs 0.34.
- Every interval resamples whole franchises (1,000 draws); the out-of-sample interval refits the model on every draw, so it carries the training uncertainty too.
- Logic tests on made-up data (`tests/test_explosive_plays.py`) check the explosive flag at its cut-offs, that the two EPA parts add up to the total, that the variance and Pratt shares add up, that a planted repeatable rate is found and a random one is not, and that the out-of-sample test credits a predictor that carries real signal and not one that is noise.

## Limitations

- Explosive plays are defined by yards, not by EPA. A 10-yard run on 3rd-and-15 counts and a 9-yard touchdown run does not. Four other cut-offs are tested under Validation and in `robustness_definitions.csv`.
- Penalties on a play are in its EPA but not in its yards, so a long pass wiped out by a penalty is not explosive, and a defensive pass interference flag that gains 40 yards is not either.
- Eight seasons give 256 team-seasons and 96 test pairs, so the out-of-sample intervals are wide; the forecast test can rule out a large gain, not a small one.
- Year-to-year r mixes the trait with roster, coaching and quarterback changes. The study does not follow players, so it cannot say whether big-play ability belongs to the receiver, the quarterback, the play-caller or the line.
- Opponents are not adjusted for. Part of a defense's explosive plays allowed is who it played.
- The 2026 table regresses each team toward the league by the k above; it does not use last season, so it is a read of this season only.

## Next steps

- Credit explosive plays to players (receiver, quarterback, back, play-caller) to see whose big-play ability carries over when he changes teams.
- Adjust for opponents, to separate a defense's explosive plays allowed from its schedule.
- Define explosive plays by EPA or success over expected instead of yards, and test whether that version repeats better.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.explosive_plays
```
Code: [`projects/explosive_plays.py`](../../projects/explosive_plays.py)

## Files in this folder

| File | What it holds |
|---|---|
| [`repeatability.csv`](repeatability.csv) | Every side and metric: split-half r with interval, odd/even r, k in plays and games, year-to-year r with interval |
| [`team_seasons.csv`](team_seasons.csv) | Every team-season: EPA per play, explosive rate, EPA on the other plays, the two EPA parts, point differential |
| [`prediction.csv`](prediction.csv) | Out-of-sample R² of each next-season model, offense, defense and net |
| [`robustness_definitions.csv`](robustness_definitions.csv) | The headline tests under four other explosive cut-offs |
| [`teams_<season>.csv`](teams_2026.csv) | The season in progress: each team's explosive rate and EPA on the other plays, raw and regressed, offense and defense |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 13 Metric Stability Atlas](../13-metric-stability-atlas/) &nbsp;|&nbsp; [15 Third Downs and the Red Zone →](../15-third-down-luck/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Explosive Plays*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/14-explosive-plays</sub>
