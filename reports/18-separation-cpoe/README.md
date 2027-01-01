<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 17 Short Yardage](../17-short-yardage/) &nbsp;|&nbsp; [19 Play Action and Motion →](../19-play-action-motion/)</sub>

# 18 Separation and CPOE
### Separation belongs to the receiver and explains little of a quarterback's CPOE, and the tracking version of CPOE does not forecast a quarterback better

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2016-2026](https://img.shields.io/badge/seasons-2016--2026-1d2433) ![method: Next Gen Stats tracking](https://img.shields.io/badge/method-Next%20Gen%20Stats%20tracking-c2410c) ![method: CPOE](https://img.shields.io/badge/method-CPOE-c2410c) ![method: variance decomposition](https://img.shields.io/badge/method-variance%20decomposition-c2410c) ![method: year-to-year stability](https://img.shields.io/badge/method-year--to--year%20stability-c2410c) ![method: out-of-sample test](https://img.shields.io/badge/method-out--of--sample%20test-c2410c) ![method: player bootstrap](https://img.shields.io/badge/method-player%20bootstrap-c2410c) ![method: hypothesis failed](https://img.shields.io/badge/method-hypothesis%20failed-c2410c)

**TL;DR**

- Each yard of receiver separation at the catch point adds 3.8 points of CPOE (95% interval 3.5 to 4.1; 12,853 receiver-games, NFL Next Gen Stats tracking), but across quarterback-seasons his targets' separation explains 2.3% of box-score CPOE and nothing out of sample (R² -0.037).
- Separation travels with the receiver: it repeats at r = 0.56 for receivers who change teams (0.57 when they stay), while the separation of a quarterback's targets falls to 0.12 when he changes teams (0.42 when he stays).
- Box-score (nflfastR) and tracking (NGS) CPOE agree at r = 0.87; the part only tracking sees is 19% of box-score CPOE (95% interval 13% to 25%), and tracking CPOE forecasts next season's EPA per dropback no better (out-of-sample R² 0.046 vs 0.065).

<p align="center"><img src="two_cpoe.png" width="720" alt="Box-score CPOE (nflfastR) against tracking CPOE (Next Gen Stats) for the latest full season's qualified passers."></p>
<p align="center"><sub>Box-score CPOE (nflfastR) against tracking CPOE (Next Gen Stats) for the latest full season's qualified passers.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| CPOE points per yard of separation at the catch point (95% interval) | **3.8 (3.5 to 4.1)** |
| Box-score CPOE explained by his targets' separation: in sample / out of sample | **2.3% / -0.037 R²** |
| Box-score vs tracking CPOE, r (95% interval) | **0.87 (0.83 to 0.90)** |
| Share of box-score CPOE only tracking sees | **19% (13% to 25%)** |
| Separation year to year: receivers who moved / quarterbacks who moved | **0.56 / 0.12** |
| Year-to-year r: box-score / tracking CPOE | **0.34 / 0.41** |
| Next-season EPA per dropback, out-of-sample R²: box-score / tracking CPOE | **0.065 / 0.046** |
| Attempts with a measured separation | **57% of 173,256** |

## Why it matters for a club

- **Quarterback evaluation and pro scouting:** box-score CPOE is not badly polluted by open receivers. Separation is the receiver's and barely moves a quarterback's season CPOE, so a club can keep using public CPOE for quarterbacks while reading the tracking version next to it, not instead of it.
- **Pro personnel (receivers):** separation at the catch point is one of the steadier receiver traits here, and it holds when a receiver changes teams, so it is a fair input to a receiver evaluation (with the caveat that it is measured when the ball arrives).
- **The draft room and free agency for quarterbacks:** a passer whose box-score CPOE sits well above his tracking CPOE was throwing easier balls than the play-by-play shows; that gap repeats, so it is a question for the film, not noise.
- **Analytics staff:** the next step is the frame-level version on the club's own tracking feed (or the public Big Data Bowl files), which measures separation on every throw instead of a game average.

## The question

**How much of a quarterback's CPOE is his receivers' separation, and is the tracking version of CPOE the better quarterback number?**

CPOE (completion percentage over expected) is the public quarterback accuracy number. nflfastR's CPOE is built from play-by-play: how far the ball went, where it went, down, distance and the game state. It cannot see how open the receiver was. The NFL's Next Gen Stats (NGS) CPOE is built from player tracking, so its expected completion rate knows the separation between the receiver and the nearest defender when the ball arrives, the pass rush and the quarterback's movement. The common argument I test: box-score CPOE credits quarterbacks for open receivers, and the tracking version, which sees separation, is the better quarterback number. It failed.

**Inspired by:** the public completion-probability models of [nflfastR](https://github.com/nflverse/nflfastR) (Sebastian Carl and Ben Baldwin) and Next Gen Stats ([introduced for 2018](https://www.nfl.com/news/next-gen-stats-introduction-to-completion-probability-0ap3000000964655), [rebuilt for 2025](https://www.nfl.com/news/next-gen-stats-new-advanced-metrics-you-need-to-know-for-the-2025-nfl-season)), and the Big Data Bowl work on receiver separation.  

## Data

nflverse play-by-play 2016-2025 (nflfastR's completion probability `cp` and `cpoe`, and EPA; 173,256 regular-season pass attempts), and nflverse's copy of the NFL Next Gen Stats passing and receiving tables, season and weekly rows (2026 through Week 14, used only for the current board). Separation is NGS's average distance in yards from the receiver to the nearest defender at the moment of the catch or the incompletion, from the player-tracking chips. NGS posts a receiver's weekly row only when he had 5+ targets that week, so 57% of attempts (98,902) carry their target's separation for that game. Quarterbacks are the 407 NGS-qualified quarterback-seasons (112 passers, median 421 attempts). Pulled 2026-12-16.

## Results

### 1. At the catch point, each yard of separation adds 3.8 points of CPOE.

Over 12,853 receiver-games (98,902 targets), a receiver's catch rate over nflfastR's expectation rises 3.8 (95% interval 3.5 to 4.1) points per yard of his average separation that game (target-weighted slope, interval resampling receivers). Under 1 yard he caught 47% of 412 targets against 56% expected (-9.3 points); at 5+ yards, 78% of 2,662 against 71% (+7.0). The catch rate itself rises 7.3 points per yard; nflfastR's expected rate catches 3.5 of those, because open receivers tend to be on shorter, easier throws, and misses the other 52%. Cushion at the snap, measured before the play develops, barely moves CPOE (r = 0.03, against 0.22 for separation).

<p align="center"><img src="cpoe_by_separation.png" width="720" alt="Catch rate over nflfastR's expectation by the receiver's average separation at the catch point that game."></p>
<p align="center"><sub>Catch rate over nflfastR's expectation by the receiver's average separation at the catch point that game.</sub></p>

### 2. Across quarterback-seasons, the separation of his targets explains 2.3% of box-score CPOE, and nothing out of sample.

In sample the R² is 0.023 (95% interval 0.001 to 0.072), resampling quarterbacks, at 2.1 points of CPOE per yard of separation; with NGS aggressiveness (the share of his throws into a window under a yard) added, 5.0%. Fit on 2016-2020 and scored on 2021-2025, separation's R² is -0.037: it predicts a quarterback's CPOE worse than the league average does. A quarterback's targets do not vary much in separation over a season (SD 0.26 yards between quarterbacks against 0.94 between receiver-games), so it cannot carry much of a 3.7-point spread in CPOE.

### 3. Box-score and tracking CPOE mostly agree (r = 0.87); the part only tracking sees is 19% of box-score CPOE.

Box-score CPOE is tracking CPOE plus the gap between the two expected-completion models (tracking minus box score; a residual SD of 1.1 points comes from the two sources counting slightly different throws). The gap carries 19% of the variance in box-score CPOE between quarterbacks (95% interval 13% to 25%), and tracking CPOE 77%. Separation is only part of that gap: the gap tracks his targets' separation at r = 0.38 (0.25 to 0.50) and his tight-window rate at r = -0.37; the rest is what tracking sees and play-by-play does not, such as the rush and the quarterback's movement at the throw. On 285 quarterback-seasons from 2018-2024, before NGS rebuilt its model for 2025, the gap's share is 21%.

### 4. Separation travels with the receiver, not with the quarterback.

A receiver's separation repeats from one season to the next at r = 0.57 (95% interval 0.50 to 0.63) when he stays (553 receiver-seasons with 30+ measured targets) and 0.56 (95% interval 0.46 to 0.65) when he changes teams (105). The separation of a quarterback's targets repeats at 0.42 (95% interval 0.28 to 0.53) when he stays and 0.12 (95% interval -0.13 to 0.32) when he changes teams (52). Separation is mostly the receiver's (and his scheme's), so a quarterback should not be charged or credited for it.

<p align="center"><img src="separation_follows.png" width="720" alt="Year-to-year r of separation for receivers and for quarterbacks' targets, split by whether the player changed teams, with 95% intervals."></p>
<p align="center"><sub>Year-to-year r of separation for receivers and for quarterbacks' targets, split by whether the player changed teams, with 95% intervals.</sub></p>

### 5. Tracking CPOE repeats about as well as box-score CPOE but forecasts next season no better.

Over 261 consecutive seasons by the same quarterback, box-score CPOE repeats at r = 0.34 (95% interval 0.21 to 0.45) and tracking CPOE at 0.41 (95% interval 0.27 to 0.51); the difference, +0.07 (95% interval -0.03 to +0.15), is not clear of zero. For next season's EPA per dropback, box-score CPOE correlates at 0.30 and tracking CPOE at 0.23. Out of sample (fit on 142 pairs starting 2016-2020, tested on 119 starting 2021-2024), R² for next season's EPA per dropback is 0.065 from box-score CPOE and 0.046 from tracking CPOE, a difference of -0.019 (95% interval -0.090 to +0.052); box-score CPOE with separation removed, 0.030. EPA per dropback alone gives 0.196, and adding either CPOE to it changes little (0.198 box score, 0.194 tracking; the gain from adding box-score CPOE is +0.002 (95% interval -0.055 to +0.025)). Adding his targets' separation as well changes it by +0.006 (95% interval -0.061 to +0.033).

<p align="center"><img src="which_cpoe.png" width="720" alt="How well each version of CPOE repeats and how well it lines up with next season's EPA per dropback, with 95% intervals."></p>
<p align="center"><sub>How well each version of CPOE repeats and how well it lines up with next season's EPA per dropback, with 95% intervals.</sub></p>

### 6. The 2025 board: who box-score CPOE flatters and who it shortchanges.

Among 42 qualified passers, tracking and box-score CPOE rank them alike (rank r = 0.88). Measured as tracking minus box-score expected completion, in points over the league, tracking rated the throws easiest against what play-by-play expected for L.Jackson (BAL, +4.6), J.Dart (NYG, +2.7), J.Burrow (CIN, +2.6), so box-score CPOE flatters them; it rated them hardest for J.Flacco (CIN, -4.0), D.Mills (HOU, -3.8), S.Sanders (CLE, -3.6), so box-score CPOE undersells them. Separation itself moves no qualified 2025 passer's box-score CPOE by more than 2.5 points. 2026 through Week 14 (38 passers): easiest T.Huntley (BAL, +6.7), D.Watson (CLE, +5.4), J.Burrow (CIN, +3.1); hardest D.Jones (IND, -3.4), J.Brissett (ARI, -3.3), C.Stroud (HOU, -3.3). Both boards are in `qb_board_2025.csv` and `qb_board_2026.csv`.

## Method

- **Attempts:** regular-season pass attempts with nflfastR's completion probability, sacks, spikes and two-point tries left out. Box-score CPOE = completions minus the sum of nflfastR's `cp`, per 100 attempts (the mean of `cpoe`).
- **Separation of a quarterback's targets:** each attempt takes its receiver's NGS average separation for that game, when NGS has a weekly row for him (5+ targets); the quarterback-season value is the mean over his measured attempts (median coverage 56%, range 24% to 78%).
- **Tracking CPOE and the gap:** NGS season rows give expected completion and CPOE for qualified passers. Gap = NGS expected completion minus nflfastR expected completion, so box-score CPOE is close to tracking CPOE plus the gap. Every quarterback number is centred on its season's mean before it is compared, so league-wide shifts (including the 2025 rebuild of the NGS model) are not read as player signal.
- **Shares:** the share of box-score CPOE carried by a part = cov(CPOE, part) / var(CPOE); the parts' shares add up to one.
- **Receiver against quarterback:** year-to-year r of separation for receiver-seasons with 30+ measured targets on one team, split by whether the receiver changed teams; the same for the separation of a quarterback's targets, split by whether the quarterback changed teams.
- **Which CPOE to trust:** year-to-year r and the correlation with next season's EPA per dropback (nflfastR `qb_epa`), over consecutive seasons by the same quarterback. The forecast test fits a one- or two-variable linear model on pairs starting 2016-2020 and scores R² on pairs starting 2021-2024 against the training mean; its intervals resample quarterbacks in both sets and refit on every draw (1,000 draws). Separation-removed CPOE subtracts the training seasons' slope of CPOE on separation (3.58 points per yard).

**In equations**

- $`\text{CPOE}_{\text{box}} = \bar{c} - \bar{p}_{\text{nflfastR}}`$, $`\text{CPOE}_{\text{tracking}} = \bar{c} - \bar{p}_{\text{NGS}}`$, so $`\text{CPOE}_{\text{box}} \approx \text{CPOE}_{\text{tracking}} + (\bar{p}_{\text{NGS}} - \bar{p}_{\text{nflfastR}})`$.
- Share of $`\text{CPOE}_{\text{box}}`$ carried by a part $`= \operatorname{cov}(\text{CPOE}_{\text{box}}, \text{part}) / \operatorname{var}(\text{CPOE}_{\text{box}})`$.
- $`R^2_{\text{oos}} = 1 - \sum_{\text{test}} (y - \hat{y}_{\text{train fit}})^2 / \sum_{\text{test}} (y - \bar{y}_{\text{train}})^2`$.

## Validation

- Held out: separation's fit to quarterback CPOE on 2016-2020 scores R² -0.037 on 2021-2025 (with aggressiveness -0.024; the tracking gap +0.093).
- Forecast test of next season's EPA per dropback: fit on 142 pairs starting 2016-2020, scored on 119 starting 2021-2024; intervals resample quarterbacks in both sets and refit on every draw (1,000 draws).
- Before the 2025 rebuild of the NGS model (2018-2024 only, 285 quarterback-seasons): box-score vs tracking r = 0.86, gap share 21%, separation R² 1.2%.
- Every interval resamples whole players (receivers or quarterbacks), so a player's repeat seasons are not counted as independent.
- Logic tests on made-up data (`tests/test_separation_cpoe.py`) check the attempt filter, the separation join, receiver-game CPOE, the weighted slope, the separation bins, the gap, the shares adding to one, the season pairing, and the frame-level nearest-defender, arrival-frame and ball-distance functions in `nflan/tracking.py`.

## Limitations

- This is tracking-derived, not frame-level: NGS publishes separation as a per-game average for receivers with 5+ targets, so I see a receiver's typical separation that game, not the separation on each throw, and 43% of attempts have none. The frame-level version is the next step (below).
- Separation is measured when the ball arrives, so it carries the quarterback's timing and placement as well as the route, and a catch and an incompletion end at different moments. Finding 4 is the check on how much is the receiver's.
- I see only the receiver the quarterback threw to, not the open receivers he passed up, so this cannot grade reads.
- The NGS expected-completion model is the NFL's and is not public; it was introduced for 2018 and rebuilt for 2025. Centring by season handles a level shift, not a change in what the model rewards; the 2018-2024 check in finding 3 is the guard.
- Qualified passers only (NGS season rows), 407 quarterback-seasons and 261 consecutive pairs; the forecast test has 119 test pairs, so its intervals are wide.

## Next steps

- Frame-level separation on every throw from x-y tracking (the NFL's Big Data Bowl 2026 files: 2023 passing plays with tracking before and after the throw and the ball's landing spot), with `nflan/tracking.py`: separation at the throw and at arrival, then a completion model that knows them, against nflfastR's on the same plays.
- Credit separation to the route and the receiver, net of scheme, with receivers who change teams as the test.
- Grade the read: separation of the open receivers the quarterback did not throw to, which needs every receiver's x-y at the throw.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.separation_cpoe
```
Code: [`projects/separation_cpoe.py`](../../projects/separation_cpoe.py); frame-level x-y functions for the next step in [`nflan/tracking.py`](../../nflan/tracking.py).

## Files in this folder

| File | What it holds |
|---|---|
| [`cpoe_by_separation.csv`](cpoe_by_separation.csv) | Receiver-game targets, catches, expected catches and CPOE by separation bin |
| [`separation_follows.csv`](separation_follows.csv) | Year-to-year r of separation for receivers and quarterbacks' targets, movers against stayers, with 95% intervals |
| [`qb_board_2025.csv`](qb_board_2025.csv) | Every qualified passer (one file per season): box-score and tracking CPOE, the gap over the league, his targets' separation over the league and the CPOE it accounts for, coverage, aggressiveness |
| [`qb_board_2026.csv`](qb_board_2026.csv) | Every qualified passer (one file per season): box-score and tracking CPOE, the gap over the league, his targets' separation over the league and the CPOE it accounts for, coverage, aggressiveness |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 17 Short Yardage](../17-short-yardage/) &nbsp;|&nbsp; [19 Play Action and Motion →](../19-play-action-motion/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Separation and CPOE*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/18-separation-cpoe</sub>
