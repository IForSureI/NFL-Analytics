<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 18 Separation and CPOE](../18-separation-cpoe/) &nbsp;|&nbsp; [20 Coaching Changes →](../20-coaching-changes/)</sub>

# 19 Play Action and Motion
### Play action adds value, motion by itself does not, and a good run game is not needed

![status: published](https://img.shields.io/badge/status-published-0b6e4f) ![seasons: 2022-2026](https://img.shields.io/badge/seasons-2022--2026-1d2433) ![method: FTN charting](https://img.shields.io/badge/method-FTN%20charting-c2410c) ![method: EPA](https://img.shields.io/badge/method-EPA-c2410c) ![method: fixed effects](https://img.shields.io/badge/method-fixed%20effects-c2410c) ![method: clustered errors](https://img.shields.io/badge/method-clustered%20errors-c2410c) ![method: out-of-sample test](https://img.shields.io/badge/method-out--of--sample%20test-c2410c) ![method: diminishing returns](https://img.shields.io/badge/method-diminishing%20returns-c2410c)

**TL;DR**

- Play action adds +0.047 EPA per dropback (95% interval +0.025 to +0.070; 18,415 fakes since 2022) once the situation, quarterback and defense are held fixed, 52% of its raw edge; the gain is big plays, with more sacks.
- Motion before or at the snap changes EPA by -0.009 on dropbacks (-0.026 to +0.008) and -0.005 on runs (-0.019 to +0.008), even as its use went from 37% of plays to 58%.
- How well a team runs changes the value of its fakes by +0.0005 per 0.05 EPA per run (-0.015 to +0.016); 10 more points of use change it by +0.004, with an interval (-0.036 to +0.043) too wide to call it flat.

<p align="center"><img src="edges.png" width="720" alt="What play action and motion add in EPA per play: the raw gap in gray, and the gap with the situation, offense and defense held fixed in colour."></p>
<p align="center"><sub>What play action and motion add in EPA per play: the raw gap in gray, and the gap with the situation, offense and defense held fixed in colour.</sub></p>

## Key numbers

| Measure | Value |
|---|---|
| Play action, EPA per dropback: raw / situation held fixed (95% interval) | **+0.091 / +0.047 (+0.025 to +0.070)** |
| Play action: 20-yard plays / sacks / success, percentage points | **+4.4 / +1.4 / -1.0** |
| Motion, EPA per play: dropbacks | **-0.009 (-0.026 to +0.008)** |
| Motion, EPA per play: designed runs | **-0.005 (-0.019 to +0.008)** |
| Change in the play-action edge per 10 points of use | **+0.004 (-0.036 to +0.043)** |
| Change in the play-action edge per 0.05 EPA per run | **+0.001 (-0.015 to +0.016)** |
| Play-action edge fit on 2022-2023 / on 2024-2026 | **+0.071 / +0.034** |
| Year to year, r: play-action rate / a team's play-action edge | **0.36 / -0.01** |

## Why it matters for a club

- **Offensive coordinator:** the play fake earns its place, most clearly on first down, and its value does not move with how well the team runs, so a cold run game is no reason to drop it. Price it as a shot call: bigger plays, more sacks.
- **Offensive coordinator, on motion:** motion is not worth points by being there. Use it for a reason (to read the coverage, to get a leverage matchup) and do not expect a higher motion rate by itself to lift the offense.
- **Self-scout and quality control:** a team's gain per fake over one season is mostly noise, so grade the calls and the film, not the season split.
- **Opponent scouting:** play-action and motion rates do carry over from year to year, so last season's rates are a fair first read on a staff that stayed.

## The question

**Are play action and pre-snap motion worth it with the situation held fixed, do they hold when used more, and does play action need the run?**

Every offensive staff is told to fake more and move more, and that the fake only works once the run is established. Are play action and pre-snap motion worth it once the situation is held fixed, do they still pay when a team uses them more, and does play action need a good run game? My bets before running the controlled models: play action keeps most of its raw edge, the edge shrinks with use, it does not need the run, and motion is worth a little on passes and nothing on runs.

**Inspired by:** the public work on whether running well helps the play fake, by Ben Baldwin (Football Outsiders) and Josh Hermsmeyer (FiveThirtyEight). What is new here is the FTN charting: motion as well as play action, every season since 2022, and a direct test of what happens as use rises.  

## Data

nflverse play-by-play, 2022-2026 regular seasons (162,992 runs and dropbacks; 2026 through Week 16), joined play by play to FTN Data via nflverse (play action, motion, run-pass option and screen flags; every play matched) and to nflverse participation for offensive personnel (2022-2025; 2026 is not posted). Pulled 2027-01-02. FTN's charting is licensed CC-BY-SA 4.0.

## Results

### 1. Play action adds +0.047 EPA per dropback with the situation held fixed, 52% of its raw edge.

Dropbacks with a fake averaged +0.100 EPA and those without +0.009, a raw gap of +0.091 (+0.071 to +0.111) on 18,415 fakes in 87,012 dropbacks. Part of that is when teams fake and who is throwing; against the same down, distance, field position, score, clock, personnel, quarterback and defense the edge is +0.047 (95% interval +0.025 to +0.070). My bet that it keeps most of the raw edge mostly failed: about half is the situation. It is a bigger-play call, not a safer one: +4.4 points of 20-yard plays (+3.8 to +4.9), +1.0 yards a dropback and throws +1.5 yards deeper, but +1.4 points of sack rate (+0.9 to +1.9) and -1.0 points of success rate (-1.9 to -0.1). Interceptions: +0.11 points (-0.14 to +0.37).

### 2. The clearest edge is on first down.

By situation: 1st down +0.069 (+0.042 to +0.096); 2nd and 1-6 -0.033 (-0.084 to +0.019); 2nd and 7+ +0.007 (-0.040 to +0.055); 3rd/4th and 1-3 +0.150 (+0.012 to +0.288); 3rd/4th and 4+ +0.197 (-0.001 to +0.395). Third and fourth down rest on few fakes (907 and 278), so I would not build a plan on those two. From shotgun or pistol the edge is +0.050 (+0.018 to +0.082) and from under center +0.036 (-0.016 to +0.088), and those intervals overlap almost entirely.

### 3. Motion by itself adds nothing I can measure on passes, and nothing on runs.

On 96,990 dropbacks the raw gap is +0.022 (+0.006 to +0.039); with the situation, quarterback and defense held fixed it is -0.009 (95% interval -0.026 to +0.008). On 63,903 designed runs it is -0.005 (95% interval -0.019 to +0.008). The raw edge on passes comes from who uses motion and when. My bet on a small gain on passes failed. This is all motion before or at the snap together, because the flag does not separate a shift from a man running at the snap. Play action's edge with motion is +0.057 (+0.029 to +0.085) and without it +0.039 (+0.005 to +0.073).

### 4. Teams that fake more do not measurably get less from each fake, but the test is loose.

Measured by a team's play-action rate in its other games that season, each 10 points of extra use moves the edge by +0.004 (95% interval -0.036 to +0.043). That interval is nearly as wide as the edge itself, so it rules out neither a flat edge nor one that is mostly gone after 10 more points of use. The heaviest quarter of users (25-40% of dropbacks) still got +0.045 (+0.006 to +0.084). Inside a game the first three fakes were worth +0.067 (+0.034 to +0.099), the next three +0.035 (-0.002 to +0.072) and the rest +0.030 (-0.011 to +0.072); the slope per fake already shown is -0.005 (95% interval -0.012 to +0.002), so the drop is suggestive, not established. Motion shows the same: +0.009 (95% interval -0.007 to +0.025) per 10 points of use.

<p align="center"><img src="usage.png" width="720" alt="The adjusted play-action edge by how often the team fakes in its other games, and by how many fakes the defense has already seen that day, with 95% intervals."></p>
<p align="center"><sub>The adjusted play-action edge by how often the team fakes in its other games, and by how many fakes the defense has already seen that day, with 95% intervals.</sub></p>

### 5. Play action does not need a good run game.

Each extra 0.05 EPA per designed run in a team's other games (about 0.8 standard deviations) changes the edge by +0.001 (95% interval -0.015 to +0.016); each 5 points of rushing success by -0.0001 (95% interval -0.0218 to +0.0217). The worst fifth of run games got +0.047 (+0.001 to +0.093) from a fake and the best fifth +0.062 (+0.017 to +0.106). Inside the game, neither how well the runs have gone so far (+0.011 (-0.003 to +0.025) per 10 points of success) nor how many there have been (-0.003 (-0.017 to +0.011) per five runs) moves it measurably. The one hint the other way is run frequency: teams that run 5 points more often get +0.026 (+0.006 to +0.045) more per fake (p = 0.011). It is one of five run-game tests, and with that counted (Bonferroni p = 0.055) I read it as borderline.

<p align="center"><img src="run_game.png" width="720" alt="The adjusted play-action edge for teams split into fifths by how well they run, with 95% intervals."></p>
<p align="center"><sub>The adjusted play-action edge for teams split into fifths by how well they run, with 95% intervals.</sub></p>

### 6. Play action's edge may be fading since 2022, and motion's has not followed its use.

By season the play-action edge is 2022 +0.094; 2023 +0.050; 2024 +0.055; 2025 +0.038; 2026 -0.003, a change of -0.019 (95% interval -0.033 to -0.004) a season. 2026 alone is -0.003 (-0.055 to +0.049). I looked at this after seeing the seasons, and with 2022 left out the slope is -0.017 (-0.037 to +0.004), so it is a warning, not a finding I would bet on. Motion went from 37% of plays to 58% while its edge on passes moved by +0.006 (-0.006 to +0.018) a season.

<p align="center"><img src="trend.png" width="720" alt="How often teams used motion and play action each season, and the adjusted edge of each that season, with 95% intervals."></p>
<p align="center"><sub>How often teams used motion and play action each season, and the adjusted edge of each that season, with 95% intervals.</sub></p>

### 7. How often a team fakes is a trait; how much it gains from a fake is mostly noise.

Play-action rate repeats from season to season at r = 0.36 (0.20 to 0.49) and motion rate at 0.75. A team's own play-action edge repeats at -0.01 (-0.17 to 0.13), and 0.09 between odd and even weeks. The spread of team edges (0.16) is about what sampling noise alone gives (0.16). In 2026 the heaviest users are CHI (32%), MIN (30%), DET (30%) and the lightest CIN (14%), ARI (16%), PIT (16%); motion is highest for SF (77%), LA (73%), TB (69%) and lowest for PIT (46%), TEN (48%), DAL (48%).

## Method

- **Plays:** regular-season runs and dropbacks (throws, sacks, scrambles) with an EPA value, kneels, spikes and trick plays out. Play action is measured on dropbacks that are not run-pass options (2,469) or screens (7,509); motion on all dropbacks and on designed runs separately.
- **2022 scrambles are out** (905 plays). FTN marks 2% of them as play action against 26% from 2023 on, so the flag was not recorded on scrambles that year.
- **Controls:** down by distance, field position, score, quarter by two-minute window, win probability, home field and personnel grouping, plus an average for every quarterback-season (team-season on runs) and every defense-season. Both the outcome and the call are stripped of these, then compared.
- **Use and run game:** a play's team numbers come from that team's other games in the season, so a play never helps set its own usage or run-game number.
- **Intervals:** standard errors clustered by game for average edges and by franchise (32) for anything that depends on how a team plays.
- **What it is worth:** if the average edge held for the added fakes, 10 more points of play action on 33 dropbacks a game would be 2.6 points a season (1.4 to 3.9).

**In equations**

- $`\tilde{y}_i = \beta\,\tilde{d}_i + e_i`$, where $`\tilde{y}`$ is EPA and $`\tilde{d}`$ the play-action (or motion) flag, each with the situation controls and the quarterback-season and defense-season averages removed.
- For use and the run game, $`\tilde{y}_i = \beta\,\tilde{d}_i + \gamma\,\widetilde{d_i m_i} + e_i`$, where $`m`$ is the team's number in its other games, and $`\gamma`$ is how the edge changes with it.

## Validation

- Held out: the play-action edge is +0.071 fit on 2022-2023 and +0.034 (+0.005 to +0.062) on 2024-2026: the sign holds, at about 47% of the size. Motion on dropbacks is -0.019 and -0.002.
- As a forecast of one play the earlier edge is no use: it changes the later seasons' squared error by -0.21 parts in 10,000 (-3.40 to +2.79). The edge is an average over hundreds of calls.
- Play-action edge under other choices: run-pass options and screens put back +0.045 (+0.025 to +0.066); scrambles out +0.051 (+0.028 to +0.074); 2022 out +0.037 (+0.012 to +0.062); win probability 10-90%, last two minutes of halves out +0.045 (+0.019 to +0.071); 1st and 2nd down only +0.032 (+0.009 to +0.054); seasons with personnel data only +0.058 (+0.033 to +0.083); personnel not held fixed +0.052 (+0.030 to +0.074); quarterback alignment held fixed +0.047 (+0.020 to +0.075).
- Motion on dropbacks under other choices: screens and run-pass options out -0.007 (-0.026 to +0.012); 2022 out -0.003 (-0.022 to +0.017); win probability 10-90%, last two minutes of halves out -0.007 (-0.028 to +0.013); play action held fixed -0.013 (-0.031 to +0.004).
- Logic tests on made-up plays (`tests/test_play_action_motion.py`) check the sample rules, the personnel groups, the other-games averages and the in-game counts, and that the model recovers an edge and a diminishing return I built in while the raw gap does not.

## Limitations

- This is observational. Coordinators call the fake when they like the look, and the play-by-play does not show the look. The controls remove what the situation, quarterback and defense explain, not that.
- Year-to-year changes cannot settle it: teams that raised their play-action rate by 10 points gained +0.066 (+0.018 to +0.113) EPA on every dropback, far more than the extra fakes could produce on their own (+0.005), so the likelier reading is that offenses playing well fake more. For motion rate and offensive EPA the same change is +0.009 (-0.006 to +0.025).
- The motion flag is any motion before or at the snap. Motion at the snap may behave differently and is not separable here.
- 2026 has no personnel data yet, so those plays share one "unknown" grouping; with personnel dropped from every season the edge is +0.052 (+0.030 to +0.074).
- The benefit of motion to the quarterback's read of the coverage, or of a fake to later runs, is not credited to those plays.

## Next steps

- Motion at the snap, split from shifts, once a public source separates them (or from the club's tracking feed).
- The look at the snap: box count, safeties and coverage from participation data, to see how much of the remaining edge is the call and how much is the defense the coordinator saw.
- What the fake does to the next runs, and the sack cost by protection and time to throw.

## Reproduce

```bash
pip install -r requirements.txt
python -m projects.play_action_motion
```
Code: [`projects/play_action_motion.py`](../../projects/play_action_motion.py). Follows up the play-action next step in [study 06](../06-pass-run/).

## Files in this folder

| File | What it holds |
|---|---|
| [`team_seasons.csv`](team_seasons.csv) | One row per team-season: dropbacks, play-action rate, play-action edge with its standard error and its odd-week and even-week values, motion rate, EPA per play, per dropback and per run |
| [`robustness.csv`](robustness.csv) | The play-action and motion edges under every alternative sample or control, with 95% intervals and plays |
| [`findings.json`](findings.json) | Every number quoted on this page, machine-readable |

---
<sub>[← Portfolio](../../README.md) &nbsp;|&nbsp; [← 18 Separation and CPOE](../18-separation-cpoe/) &nbsp;|&nbsp; [20 Coaching Changes →](../20-coaching-changes/)</sub>

<sub>© 2026 Dylan Fanelli. All rights reserved. To cite: Fanelli, D. (2026). *Play Action and Motion*. NFL Analytics. https://github.com/IForSureI/NFL-Analytics/tree/main/reports/19-play-action-motion</sub>
