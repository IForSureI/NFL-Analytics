<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 19 Play Action and Motion](../19-play-action-motion/)</sub>

# 20 Coaching Changes
### Most of the bounce was coming anyway

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2002-2026](https://img.shields.io/badge/seasons-2002--2026-1d2433) ![method: matched controls](https://img.shields.io/badge/method-matched%20controls-c2410c) ![method: regression to the mean](https://img.shields.io/badge/method-regression%20to%20the%20mean-c2410c) ![method: franchise bootstrap](https://img.shields.io/badge/method-franchise%20bootstrap-c2410c) ![method: out-of-sample test](https://img.shields.io/badge/method-out--of--sample%20test-c2410c) ![method: Pythagorean wins](https://img.shields.io/badge/method-Pythagorean%20wins-c2410c)

**TL;DR**

- Teams that changed head coaches gained 1.7 wins the next season, but teams with the same record that kept theirs gained about as much: the new coach's share is -0.03 (-0.52 to +0.56) wins per 17 games (164 changes, 2002-2025).
- Years 2 and 3 are no clearer, +0.27 (-0.38 to +1.02) and -0.08 (-0.73 to +0.54) wins, and neither experience nor side of the ball separates the hires.
- Clubs weigh a win of luck 86% as heavily as an earned win when they fire a coach, and 21 of 152 firings followed a record two or more wins worse than the scoring.

<p align="center"><img src="bounce.png" width="720" alt="Wins per 17 games for teams that changed coaches and for teams with the same record and margin that did not, from two seasons before the hire to three after."></p>
<p align="center"><sub>Wins per 17 games for teams that changed coaches and for teams with the same record and margin that did not, from two seasons before the hire to three after.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Wins gained in year 1, raw | **+1.68 (+1.13 to +2.32)** |
| Wins against matched teams: year 1 / year 2 / year 3 | **-0.03 / +0.27 / -0.08** |
| Year 1, 95% interval: wins / points a game / net EPA per play | **-0.52 to +0.56 / -1.34 to +0.43 / -0.020 to +0.009** |
| First-time minus second-chance coach, wins in year 1 | **+0.47 (-0.50 to +1.40)** |
| Offensive minus defensive background, wins in year 1 | **+0.43 (-0.76 to +1.67)** |
| Chance of a firing per earned win / per win of luck, points | **-5.8 / -5.0** |
| Hires who open a second / third season | **88% / 69%** |

## Why it matters for a club

- **Ownership:** budget for the bounce before crediting anyone with it. A bad team's next season is usually better under the old coach too, so the case for a change has to rest on something the record does not show.
- **General manager:** before a firing, put the point margin and EPA next to the record. A record two wins under the scoring is the kind that comes back by itself.
- **Search committee:** nothing here supports a rule about first-time or second-chance coaches, or about offense or defense. Judge the candidate, not the category.
- **Pro scouting and schedule planning:** do not mark an opponent up for its new coach. Forecast it from last year's margin and its quarterback.

## The question

**Does a new head coach make a team better, or was it due to bounce back anyway, and do clubs fire coaches for bad luck?**

About 7 clubs change head coaches every year, and 63% of them win more the next season. Did the coach do that, or do bad teams bounce back whoever is in charge? And when a club fires its coach, was the team bad or unlucky? My bets before running the matched comparison: most of the first-year gain is the bounce, the part left for the coach is too small to tell from zero, first-time and second-chance hires do about the same, and clubs fire for bad luck nearly as readily as for bad play.

**Inspired by:** the coaching carousel, and my own [Luck Index](../04-luck-index/), which showed that wins beyond what the scoring supports do not carry over. What is new here is the decision built on them: every change since 2002 set against teams with the same record that kept their coach.  

## Data

nflverse schedules (opening-day coach, starting quarterback, scores) and play-by-play (EPA), pulled 2027-01-02: 174 head-coaching changes from 2002 to 2026, of which the 164 through 2025 have a finished first season. The 2026 class is shown separately, through Week 16. How each coach left and each hire's background are my own coding from public biographies; the 2026 exits were checked against NFL.com's coaching tracker. Every row is in `hires.csv`.

## Results

### 1. Teams with a new coach gain 1.7 wins in year 1, and matched teams that kept theirs gain about the same.

The raw gain is +1.68 (95% interval +1.13 to +2.32) wins per 17 games. Set against teams with the same record and point margin that changed nothing, what is left for the new coach is -0.03 (95% interval -0.52 to +0.56) wins, -0.55 (-1.34 to +0.43) points a game and -0.007 (-0.020 to +0.009) net EPA per play. Following the 149 hires with three finished seasons, the matched teams' bounce is 98% of the new coaches' (6.0 to 7.5 wins against 5.8 to 7.4). My first two bets held.

### 2. Years 2 and 3 do not change that.

The effect is +0.27 (-0.38 to +1.02) wins in year 2 and -0.08 (-0.73 to +0.54) in year 3, counting the team's results whoever is coaching by then. 88% of hires open a second season and 69% a third. This rules out a large average effect, not a small one: with 164 changes I would reliably see about 0.8 wins a year or more.

### 3. No kind of hire clearly beats another.

First-time coaches are at +0.13 (-0.45 to +0.78) wins in year 1 and second-chance coaches at -0.35 (-1.18 to +0.52); the gap is +0.47 (-0.50 to +1.40). Coaches from offense are at +0.13 (-0.55 to +0.85) and from defense -0.31 (-1.18 to +0.72), a gap of +0.43 (-0.76 to +1.67). The widest gap is the quarterback: with the same passer back +0.56 (-0.17 to +1.32), with a new one -0.40 (-1.18 to +0.42), each against matched teams that also kept or changed theirs. That gap, -0.96 (-2.01 to +0.13), does not clear zero, and clubs with a passer worth keeping were in better shape to begin with.

<p align="center"><img src="splits.png" width="720" alt="Wins per 17 games against matched teams that kept their coach: all changes in years 1 to 3, then year 1 by kind of hire, with 95% intervals."></p>
<p align="center"><sub>Wins per 17 games against matched teams that kept their coach: all changes in years 1 to 3, then year 1 by kind of hire, with 95% intervals.</sub></p>

### 4. A change is not measurably a wider gamble either.

Year-1 results scatter around what the old record predicts by 3.1 wins for teams with a new coach and 3.0 for teams that kept theirs (difference +0.12 (-0.10 to +0.36)). If some hires were large gains and others large losses, the first number would be well above the second. There is some carry-over: a hire's year-1 gap to matched teams correlates with his year-2 gap at r = 0.26 (0.07 to 0.42), which could be the roster as much as the coach.

### 5. Clubs fire for bad luck about as readily as for bad play.

Each win the scoring says a team earned lowers the chance of a firing by 5.8 points (5.1 to 6.6). Each win of luck on top of that, which study 04 found does not carry over, lowers it by 5.0 (3.2 to 6.7): 86% of the weight (53% to 122%). My bet held. Teams two or more wins unlucky fired their coach 40% of the time, the rest 18%.

<p align="center"><img src="firings.png" width="720" alt="Every team-season by the wins its scoring earned and the wins it had. Orange teams fired their coach; the labelled ones are the unluckiest."></p>
<p align="center"><sub>Every team-season by the wins its scoring earned and the wins it had. Orange teams fired their coach; the labelled ones are the unluckiest.</sub></p>

### 6. 21 of 152 firings (14%) followed a record at least two wins worse than the scoring, and 20 came after a season of outscoring opponents.

The unluckiest: Dan Quinn, ATL 2020 (4-12, scoring worth 7.6 wins); Mike Riley, LAC 2001 (5-11, scoring worth 8.3 wins); Doug Marrone, JAX 2020 (1-15, scoring worth 3.9 wins); Brian Daboll, NYG 2025 (4-13, scoring worth 7.1 wins). Unlucky teams that fired the coach improved by 3.7 wins (19 teams) and unlucky teams that kept him by 2.5 (31), but the fired group had fallen further; matched, the firing is worth +0.10 (-1.14 to +1.57).

### 7. The 2026 class is 0.8 wins behind the bounce on average, through Week 16.

Expected is what teams with last year's record, margin and EPA won the next year when they kept their coach. One season of one team misses that number by about three wins either way, so read the table as a record of results, not a grade.

**The 2026 class through Week 16.** Wins per 17 games; expected comes from last year's record, margin and EPA.

| Team | New coach | 2025 wins | Expected | Record | 17-game pace | Against expected |
|---|---|---|---|---|---|---|
| BUF | Joe Brady | 12 | 9.9 | 13-2 | 14.7 | +4.9 |
| CLE | Todd Monken | 5 | 7.4 | 8-7 | 9.1 | +1.7 |
| NYG | John Harbaugh | 4 | 8.0 | 8-6-1 | 9.6 | +1.6 |
| PIT | Mike McCarthy | 10 | 8.6 | 8-6-1 | 9.6 | +1.0 |
| LV | Klint Kubiak | 3 | 6.4 | 6-9 | 6.8 | +0.4 |
| ARI | Mike LaFleur | 3 | 7.0 | 4-11 | 4.5 | -2.5 |
| BAL | Jesse Minter | 8 | 8.9 | 5-9-1 | 6.2 | -2.7 |
| TEN | Robert Saleh | 3 | 6.4 | 3-12 | 3.4 | -3.0 |
| ATL | Kevin Stefanski | 8 | 7.9 | 4-11 | 4.5 | -3.4 |
| MIA | Jeff Hafley | 7 | 7.7 | 1-14 | 1.1 | -6.5 |

### 8. Before the 2027 cycle: the teams whose record is furthest below their scoring.

HOU (6-9, scoring worth 8.4), MIA (1-14, scoring worth 3.3), DAL (5-10, scoring worth 7.2), TEN (3-12, scoring worth 4.8). I found no announced head-coaching change for 2027 when I checked on 2027-01-01, so there is no opening to read yet. `teams_2026.csv` has every team's record, earned wins and how often a record like it has led to a firing since 2001.

## Method

- **A change:** the coach for the season opener differs from the coach who opened the season before. An interim counts only if he opens the next season. New Orleans 2012 and 2013 are left out: Sean Payton was suspended, not replaced. Moves of franchise (Oakland, San Diego, St. Louis) are one club throughout.
- **The match:** every change against all team-seasons, any year, within 1.5 wins per 17 games and 3 points a game that kept their coach (a median of 58 per change; 164 of 164 changes matched). The small gap left in record, margin and EPA is removed with a line fit on the teams that kept their coach.
- **Intervals:** 2,000 resamples of whole franchises, redoing the match and the line each time.
- **Luck:** wins minus Pythagorean wins (exponent 2.37), as in study 04. The firing model is a straight line of fired or not on earned wins and luck; coaches who left by choice (22) are out of it.
- **Firings** include contracts not renewed and partings called mutual. Resignations, retirements and moves to another job are not firings.

**In equations**

- $`\hat{\tau}_k = \frac{1}{N}\sum_i \Big[ r_{i,t+k} - \frac{1}{|J_i|}\sum_{j \in J_i} r_{j,t+k} \Big]`$, where $`J_i`$ holds the team-seasons that kept their coach within the record and margin windows of change $`i`$, and $`r`$ is the result $`k`$ years on, net of a line in the base year's wins, margin and EPA fit on teams that kept their coach.
- $`P(\text{fired}) = a + b\,W^{\text{earned}} + c\,(W - W^{\text{earned}})`$, with $`W^{\text{earned}}`$ the Pythagorean wins; $`c/b`$ is the weight on luck.

## Validation

- Held out: knowing that a team changed coaches does not help forecast it. Fit on hires 2002-2013 and scored on 2014-2025 (384 team-seasons), the error is 2.98 wins with the change and 2.98 without it (squared error -0.006, 95% interval -0.083 to +0.067).
- Year-1 wins under other choices: no line adjustment -0.07 (-0.55 to +0.51); tighter match: 1 win and 2 points +0.06 (-0.51 to +0.60); wider match: 2.5 wins and 5 points -0.13 (-0.65 to +0.49); year before also held fixed -0.14 (-0.68 to +0.48); firings only -0.04 (-0.57 to +0.55); coaches who left by choice +0.04 (-1.20 to +1.47); losing teams only (under 8.5 wins) +0.07 (-0.45 to +0.64); hires 2002-2013 -0.16 (-1.08 to +0.80); hires 2014-2025 +0.07 (-1.08 to +1.12); least squares on every team-season -0.24 (-0.75 to +0.37).
- Balance: inside the windows, teams that changed coaches were 0.2 wins and 0.2 points a game worse than their matches before the line adjustment, which removes it. One season earlier they were +1.3 points a game apart (+0.10 to +2.43), so the version with that season held fixed is the one to check the headline against.
- Least squares on all 765 team-seasons gives -0.24 (-0.75 to +0.37), +0.14 (-0.46 to +0.79) and -0.12 (-0.72 to +0.45) wins for years 1 to 3.
- The opening-day coaches in the schedule file give 10 changes each in 2006, 2022 and 2026, which matches ESPN's count of those cycles (read 2027-01-01).
- Logic tests on a made-up league (`tests/test_coaching_changes.py`) check that the method finds no effect when teams only bounce back, recovers one I built in, and reads interims, relocations and resignations correctly.

## Limitations

- Matching removes what the record, margin and EPA show. It cannot see what the owner saw: a locker room, an aging roster, a quarterback about to leave. If clubs change coaches when they privately expect worse, the true effect is higher than mine.
- The match is not perfect on history. Teams that changed coaches had been better the year before the bad year (+1.26 (+0.10 to +2.43) points a game against matched teams), so they had more to bounce back to; holding that year fixed too moves the effect to -0.14 (-0.68 to +0.48) wins.
- A coaching change usually comes with new coordinators, a new roster and often a new general manager. This measures the whole package against standing still.
- When a coach is fired in season, the interim's games are part of the last year's record. The schedule file misses a few interims, which is why I read only the opening-day coach.
- Points-based wins never reach 0 or 17, so the very worst teams look a little unlucky by construction.
- An average near zero does not say that no coach matters. It says that changing one, as clubs have done it, has not beaten waiting.

## Next steps

- The 2027 openings, each read against this page as the clubs announce them.
- Coordinators: play-caller changes are more frequent than head-coaching changes and leave the roster in place.
- General managers: split the changes where the front office turned over too.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.coaching_changes
```
Code: [`projects/coaching_changes.py`](../../projects/coaching_changes.py)

## Files in this folder

| File | What it holds |
|---|---|
| [`hires.csv`](hires.csv) | Every change: old and new coach, how the old one left, experience, background, quarterback change, the base year, the three seasons after and the gap to matched teams |
| [`teams_2026.csv`](teams_2026.csv) | Every team this season: record, wins earned on points, luck, margin, EPA and how often a record like it has led to a firing |
| [`robustness.csv`](robustness.csv) | The year-1 effect under every alternative match, sample or model, with 95% intervals |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 19 Play Action and Motion](../19-play-action-motion/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Coaching Changes*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/20-coaching-changes</sub>
