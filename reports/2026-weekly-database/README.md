# 2026 Weekly Database

Every game of the season as rows: one per team per game and one per player per game, rebuilt on every weekly refresh, with five views a staff would pull on a Monday. Before ranking anyone I test which of these weekly numbers carry over, on 128 team-seasons from 2022-25. Through **Weeks 1-16 of 2026** (regular season, completed weeks only; 29,359 plays).

| | |
|---|---|
| <img src="what_repeats.png" width="100%"> | <img src="recent_form.png" width="100%"> |
| <img src="explosive_plays.png" width="100%"> | <img src="third_down_oe.png" width="100%"> |
| <img src="red_zone_td.png" width="100%"> | |

## What I found

1. **Efficiency and style repeat; red-zone touchdown rate and turnover margin barely do.** Split by odd and even weeks of the same team-season, offensive EPA per play (r = 0.64, 95% interval 0.53 to 0.73) and early-down pass rate over expected (r = 0.63, 95% interval 0.51 to 0.73) hold up, and so does the offense's explosive-play rate (r = 0.53, 95% interval 0.38 to 0.65). Red-zone touchdown rate (r = 0.06, 95% interval -0.12 to 0.23) and turnover margin (r = 0.12, 95% interval -0.02 to 0.26) are close to noise inside a season. Defense repeats less than offense (r = 0.22, 95% interval 0.05 to 0.37). ([chart](what_repeats.png))
2. **The season to date predicts the next month better than the last four weeks do.** Across every cut from Week 6 to Week 14 of 2022-25 (1,152 team-cuts), net EPA per play over the season so far correlates r = 0.46 with the next four weeks; the last four weeks alone give r = 0.38 (gap +0.09, 95% interval +0.04 to +0.14). Fit on 2022-23, the best mix puts no weight on the last four weeks beyond what the season-to-date number already holds; on 2024-25 the season-to-date number gives r = 0.48 against 0.42 for the last four weeks. Hot and cold streaks are worth a look, not a re-rating.
3. **Recent form in 2026 (Weeks 13-16).** Biggest rise over the season-to-date line: NYJ (+0.189), LAC (+0.159), IND (+0.148). Biggest drop: LA (-0.230), CIN (-0.171), DAL (-0.161). By finding 2, read these as questions for the film, not as the new level. ([chart](recent_form.png))
4. **Explosive plays.** DET leads with 11.0% of plays going for 20+ yards through the air or 10+ on the ground, then BUF (10.9%) and SF (10.9%); the league rate is 8.7%. SEA allows the fewest (5.7%). Explosive rate tracks offensive EPA closely this year (r = 0.72). The most explosive players: J.Gibbs (DET, 51), J.Cook (BUF, 41), C.Hubbard (CAR, 40). ([chart](explosive_plays.png))
5. **Third downs over expected.** Expected conversions come from yards to go alone (68% at 3rd-and-1, 41% at 3rd-and-5, 26% at 3rd-and-10, fit on 27,694 third downs from 2022-25). Best: BUF (+8.4 per 100, 48% of 178), SF (+5.7 per 100, 50% of 170), SEA (+5.3 per 100, 43% of 182). Worst: ATL (-6.1 per 100, 33% of 185), ARI (-5.8 per 100, 37% of 208), WAS (-4.3 per 100, 35% of 189). It repeats only weakly (r = 0.33, 95% interval 0.17 to 0.48), so a team well above expected is more likely to drift back than to stay. ([chart](third_down_oe.png))
6. **Red-zone touchdown rate.** The league turns 59% of 1,523 trips into touchdowns. Best: SF (40 of 54, 74%), DAL (44 of 60, 73%), CAR (42 of 59, 71%). Worst: PIT (16 of 40, 40%), NYJ (23 of 51, 45%), ARI (21 of 46, 46%). With almost no repeatability inside a season (finding 1), the ends of this list are where I would expect the most regression. ([chart](red_zone_td.png))

## The tables

| File | Rows | One row per | Holds |
|---|---|---|---|
| [`team_week.csv`](team_week.csv) | 2,654 | team per game, regular seasons 2022-2026 | points for and against; plays, EPA and success; dropbacks; explosive plays (pass and run); turnovers; sacks taken; neutral early-down plays and pass over expected; third-down attempts, conversions and expected conversions; red-zone trips and touchdowns; the same columns for the defense with a `def_` prefix |
| [`player_week.csv`](player_week.csv) | 4,685 | player per game, 2026 | passing (dropbacks, attempts, completions, yards, TD, INT, sacks, EPA, CPOE), rushing (carries, yards, TD, EPA, successes, 10+ yard runs) and receiving (targets, catches, yards, TD, air yards, EPA, 20+ yard catches) |

Every rate on this page is a sum of these columns divided by another, so any split (home and away, a date range, a division) is one query away. [`sql/05_weekly_form.sql`](../../sql/05_weekly_form.sql) builds the season and last-four-week table straight from `team_week.csv` with DuckDB.

## Method

- Data: [nflverse](https://github.com/nflverse/nflverse-data) play-by-play (EPA and expected pass rate from the nflfastR models) and nflverse schedules. A week counts once all of its games are in the file.
- Plays: runs and dropbacks (sacks and scrambles included) with an EPA value; two-point tries and no-plays out.
- Explosive: a dropback gaining 20+ yards or a run gaining 10+.
- Red-zone trip: a drive with at least one snap inside the opponent's 20; it scores when the drive ends in an offensive touchdown.
- Third downs over expected: a logistic regression of conversion (first down or touchdown) on log yards to go and a 3rd-and-1 flag, fit on 2022-25 regular-season third downs and applied unchanged to 2026. A conversion by penalty on a no-play is not counted.
- Early-down pass rate over expected: 1st and 2nd down, win probability 20-80%, outside the last two minutes of each half, averaged from nflfastR's `pass_oe`.
- Repeatability: each 2022-25 team-season split into odd and even weeks; r between the halves, with a 95% interval from resampling team-seasons 2,000 times. Split halves are half a season each, so a full-season stat repeats more than these r values suggest; the order between stats is the point.
- Recent form test: for every past season and cut week W from 6 to 14, net EPA per play over weeks 1..W and over the four weeks ending at W, against the four weeks after W. The gap's interval resamples team-seasons.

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
