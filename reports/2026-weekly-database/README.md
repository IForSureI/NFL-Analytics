# 2026 Weekly Database

Every game of the season as rows: one per team per game and one per player per game, rebuilt on every weekly refresh, with five views a staff would pull on a Monday and playoff odds for every team. Before ranking anyone I test which of these weekly numbers carry over, on 128 team-seasons from 2022-25. Through **Weeks 1-16 of 2026** (regular season, completed weeks only; 29,359 plays).

| | |
|---|---|
| <img src="what_repeats.png" width="100%"> | <img src="recent_form.png" width="100%"> |
| <img src="explosive_plays.png" width="100%"> | <img src="third_down_oe.png" width="100%"> |
| <img src="red_zone_td.png" width="100%"> | <img src="playoff_odds.png" width="100%"> |
| <img src="odds_check.png" width="100%"> | |

## What I found

1. **Efficiency and style repeat; red-zone touchdown rate and turnover margin barely do.** Split by odd and even weeks of the same team-season, offensive EPA per play (r = 0.64, 95% interval 0.53 to 0.73) and early-down pass rate over expected (r = 0.63, 95% interval 0.51 to 0.73) hold up, and so does the offense's explosive-play rate (r = 0.53, 95% interval 0.38 to 0.65). Red-zone touchdown rate (r = 0.06, 95% interval -0.12 to 0.23) and turnover margin (r = 0.12, 95% interval -0.02 to 0.26) are close to noise inside a season. Defense repeats less than offense (r = 0.22, 95% interval 0.05 to 0.37). ([chart](what_repeats.png))
2. **The season to date predicts the next month better than the last four weeks do.** Across every cut from Week 6 to Week 14 of 2022-25 (1,152 team-cuts), net EPA per play over the season so far correlates r = 0.46 with the next four weeks; the last four weeks alone give r = 0.38 (gap +0.09, 95% interval +0.04 to +0.14). Fit on 2022-23, the best mix puts no weight on the last four weeks beyond what the season-to-date number already holds; on 2024-25 the season-to-date number gives r = 0.48 against 0.42 for the last four weeks. Hot and cold streaks are worth a look, not a re-rating.
3. **Recent form in 2026 (Weeks 13-16).** Biggest rise over the season-to-date line: NYJ (+0.189), LAC (+0.159), IND (+0.148). Biggest drop: LA (-0.230), CIN (-0.171), DAL (-0.161). By finding 2, read these as questions for the film, not as the new level. ([chart](recent_form.png))
4. **Explosive plays.** DET leads with 11.0% of plays going for 20+ yards through the air or 10+ on the ground, then BUF (10.9%) and SF (10.9%); the league rate is 8.7%. SEA allows the fewest (5.7%). Explosive rate tracks offensive EPA closely this year (r = 0.72). The most explosive players: J.Gibbs (DET, 51), J.Cook (BUF, 41), C.Hubbard (CAR, 40). ([chart](explosive_plays.png))
5. **Third downs over expected.** Expected conversions come from yards to go alone (68% at 3rd-and-1, 41% at 3rd-and-5, 26% at 3rd-and-10, fit on 27,694 third downs from 2022-25). Best: BUF (+8.4 per 100, 48% of 178), SF (+5.7 per 100, 50% of 170), SEA (+5.3 per 100, 43% of 182). Worst: ATL (-6.1 per 100, 33% of 185), ARI (-5.8 per 100, 37% of 208), WAS (-4.3 per 100, 35% of 189). It repeats only weakly (r = 0.33, 95% interval 0.17 to 0.48), so a team well above expected is more likely to drift back than to stay. ([chart](third_down_oe.png))
6. **Red-zone touchdown rate.** The league turns 59% of 1,523 trips into touchdowns. Best: SF (40 of 54, 74%), DAL (44 of 60, 73%), CAR (42 of 59, 71%). Worst: PIT (16 of 40, 40%), NYJ (23 of 51, 45%), ARI (21 of 46, 46%). With almost no repeatability inside a season (finding 1), the ends of this list are where I would expect the most regression. ([chart](red_zone_td.png))
7. **Playoff odds, through Week 16.** Super Bowl favorites: SF (29%), BUF (20%), JAX (10%), DET (8%). 10 teams are above 95% to make the playoffs; still open: SEA 89%, NE 84%, NYG 81%, PIT 75%, CLE 41%, WAS 19%, GB 11%. Biggest moves on the week: SEA 52% to 89% and LA 32% to 5%. The check on 2022-2025 (2,176 team-weeks, constants fit on the other seasons): a Brier score of 0.122 for making the playoffs, against 0.250 for calling everything 50/50 and 0.127 for the same simulation run on win-loss records alone. Against records the EPA ratings are not clearly different (-0.0056, 95% interval -0.0188 to +0.0061). ([odds](playoff_odds.png), [check](odds_check.png))

## The tables

| File | Rows | One row per | Holds |
|---|---|---|---|
| [`team_week.csv`](team_week.csv) | 2,654 | team per game, regular seasons 2022-2026 | points for and against; plays, EPA and success; dropbacks; explosive plays (pass and run); turnovers; sacks taken; neutral early-down plays and pass over expected; third-down attempts, conversions and expected conversions; red-zone trips and touchdowns; the same columns for the defense with a `def_` prefix |
| [`player_week.csv`](player_week.csv) | 4,687 | player per game, 2026 | passing (dropbacks, attempts, completions, yards, TD, INT, sacks, EPA, CPOE), rushing (carries, yards, TD, EPA, successes, 10+ yard runs) and receiving (targets, catches, yards, TD, air yards, EPA, 20+ yard catches) |
| [`playoff_odds.csv`](playoff_odds.csv) | 512 | team per completed week, 2026 | record, rating in points, expected wins, and the odds of the playoffs, the division, the bye and the Super Bowl; weeks after 18 are playoff rounds |
| [`playoff_odds_backtest.csv`](playoff_odds_backtest.csv) | 2,176 | team per week, 2022-2025 | the odds I would have given, the records-only odds (`record_`), and what happened (`y_`) |

Every rate on this page is a sum of these columns divided by another, so any split (home and away, a date range, a division) is one query away. [`sql/05_weekly_form.sql`](../../sql/05_weekly_form.sql) builds the season and last-four-week table straight from `team_week.csv` with DuckDB, and [`sql/06_playoff_odds.sql`](../../sql/06_playoff_odds.sql) lists the current odds with the change from a week earlier.

## Do the playoff odds hold up?

I ran the same code after every week of 2022-2025, each season with constants fit on the other three, and scored the odds against what happened. Brier score is the average squared miss, so lower is better.

| Odds to | EPA ratings | Records only | Base rate | 50/50 | EPA minus records (95% interval) | EPA minus base rate (95% interval) |
|---|---|---|---|---|---|---|
| Make the playoffs | 0.1216 | 0.1271 | 0.2461 | 0.2500 | -0.0056 (-0.0188 to +0.0061) | -0.1245 (-0.1450 to -0.1086) |
| Win the division | 0.1226 | 0.1316 | 0.1875 | 0.2500 | -0.0090 (-0.0257 to +0.0078) | -0.0649 (-0.0960 to -0.0357) |
| Earn the bye | 0.0373 | 0.0386 | 0.0586 | 0.2500 | -0.0013 (-0.0085 to +0.0044) | -0.0213 (-0.0326 to -0.0100) |
| Win the Super Bowl | 0.0290 | 0.0291 | 0.0303 | 0.2500 | -0.0002 (-0.0025 to +0.0016) | -0.0013 (-0.0061 to +0.0019) |

| After weeks | Team-weeks | EPA ratings, playoffs | Records only, playoffs |
|---|---|---|---|
| 1-4 | 512 | 0.191 | 0.194 |
| 5-9 | 640 | 0.135 | 0.141 |
| 10-13 | 512 | 0.108 | 0.116 |
| 14-17 | 512 | 0.049 | 0.055 |

- **They mean what they say.** Grouped by tenths, the playoff odds miss the real rate by 1.6 points on average ([chart](odds_check.png)).
- **Most of the information is in the standings.** On this sample none of the four gaps over records alone is clear of zero. "Records only" is the same simulator with regressed win percentage as the rating, so it also knows the schedule and the tiebreakers. For the Super Bowl the odds are not clearly better than giving every team 1 in 32.
- **One game at a time,** the EPA rating misses next week's margin by 10.19 points on average over 1,023 games, records by 10.17, and the point spread by 9.54. The market knows about injuries and matchups; these ratings do not.
- The intervals resample the 8 conference-seasons, because the clubs in one race rise and fall together. Eight is few, so read them as rough.

How the odds are built:

- **Data.** The team rows on this page and the nflverse schedule and results, pulled 2027-01-02.
- **Rating.** Season-to-date EPA per play on offense and defense against the league, each shrunk by its own odd-even reliability (offense r = 0.63, half signal after 4.9 games; defense r = 0.19, 35.9 games). Regressing the next week's margin on the rating gap gives 66.7 points per 1.0 of EPA per play and 2.2 points for home field (1,023 games, 2022-25).
- **Simulation.** 10,000 finishes after each completed week. Each one draws every team's true strength around its rating, then plays the remaining games with 12.1 points of game-to-game noise.
- **Tiebreakers.** The [NFL's procedures](https://www.nfl.com/standings/tie-breaking-procedures) (read Dec. 30, 2026) for divisions, wild cards and seeds, restarting when a step drops a club. The last two steps, net touchdowns and the coin toss, are drawn at random. Run on the real results of 2002-2025, the code gives the wild-card games and byes that were played in 24 of 24 seasons.
- **Playoffs.** Reseeded after the wild card round, higher seed at home, Super Bowl on neutral ground. Once a round is final its results are fixed and the next refresh adds a row for it, so after Week 18 these become bracket odds.
- ">99%" and "<1%" are simulation results, not clinching math.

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
- The playoff odds use team EPA only: no injuries, no quarterback changes, no opponent adjustment, no preseason expectation, and no sense that a team with its seed locked may rest starters in Week 18.
- Player rows are play-by-play credits: the passer on dropbacks, the rusher on runs, the targeted receiver on throws. Blocking and coverage are not in them.

## Reproduce

```bash
python -m projects.weekly_db --refresh   # re-downloads the season in progress
```

Code: [`projects/weekly_db.py`](../../projects/weekly_db.py) and [`projects/playoff_odds.py`](../../projects/playoff_odds.py). Numbers: [`findings.json`](findings.json).
