<p align="center"><img src="assets/banner.png" alt="NFL Analytics by Dylan Fanelli" width="100%"></p>

<p align="center"><a href="https://github.com/IForSureI/NFL-Analytics/actions/workflows/tests.yml"><img src="https://github.com/IForSureI/NFL-Analytics/actions/workflows/tests.yml/badge.svg" alt="tests"></a> <img src="https://img.shields.io/badge/python-3.10%2B-1d2433" alt="python: 3.10+"> <img src="https://img.shields.io/badge/data-nflverse%202006--2026-1d2433" alt="data: nflverse 2006-2026"> <img src="https://img.shields.io/badge/studies-20-c2410c" alt="studies: 20"> <img src="https://img.shields.io/badge/refreshed-Dec%2029%202026-6b7280" alt="refreshed: Dec 29 2026"> <img src="https://img.shields.io/badge/license-all%20rights%20reserved-6b7280" alt="license: all rights reserved"></p>

<p align="center"><b><a href="#the-studies">Studies</a> &nbsp;|&nbsp; <a href="#what-a-club-gets">What a club gets</a> &nbsp;|&nbsp; <a href="#how-i-work">How I work</a> &nbsp;|&nbsp; <a href="#under-the-hood">Under the hood</a> &nbsp;|&nbsp; <a href="docs/glossary.md">Glossary</a> &nbsp;|&nbsp; <a href="#about">About</a></b></p>

I'm Dylan Fanelli, and this is the NFL analytics portfolio I am building toward a job in a club front office. Each study starts from a question a coach, scout or general manager actually argues about, answers it with public data and a model I built, and ends with what a club would do with the answer. I test each model out of sample or with a bootstrap where the data allows and say so where it does not, I say what the data can't show, and the numbers on the study pages are written by code from each study's `findings.json`, not typed by hand.

**Headline work:** a [fourth-down decision bot](reports/02-fourth-down-bot/) on my own win-probability model, which comes close to nflfastR out of sample without beating it (Brier 0.1494 vs 0.1481 on 80,613 plays), and a [test of whether teams overpay for sacks](reports/07-box-score-tax/): a sack beyond what pressures predict adds about \$0.57M a year to a contract, and against a pressure it is priced 2.1 times what it predicts (90% interval 1.0 to 9.0).

**Try the player evaluation board:** I also built a [player evaluation app](https://github.com/IForSureI/nfl-player-eval) in C#, React and SQL Server on the same nflverse data, with player files, position boards, 2026 projections and draft boards. [Open the live demo](https://iforsurei.github.io/nfl-player-eval/), no sign-in needed.

<p align="center"><img src="assets/at-a-glance.png" alt="Selected studies at a glance" width="100%"></p>

<p><img src="assets/img/strip-helmets.jpg" width="100%" alt="All 32 NFL helmets on one wall"></p>

## The studies

| # | Study | The question | Headline | Methods |
|---|---|---|---|---|
| 01 | [**Flag Audit**](reports/01-flag-audit/) | Do NFL flags really even out, or do some teams, quarterbacks and crews get a different game? | Road teams drew 0.27 more judgment-call flags a game than home teams in 2016-22; since 2023 the gap has averaged 0.02. The drop is real per snap (95% interval 0.01 to 0.29 per 100 snaps) but not yet in close games only, and I picked 2023 from the chart. | empirical Bayes, Wilson intervals, split-half reliability |
| 02 | [**Fourth-Down Bot**](reports/02-fourth-down-bot/) | When the math says go for it on fourth down, how often do coaches go, and can the cost be pinned on a team? | I built a win-probability model that comes close to nflfastR out of sample (Brier 0.1494 vs 0.1481 on 80,613 plays) and a fourth-down bot on top of it. Its conversion, field-goal and punt models, fit on 2016-2023, all beat the league average on 2024-2026, and a bot fit on those seasons alone changes 3.9% of the recommendations and leaves the go rate and every team on the card inside their intervals. | gradient boosting, win probability, decision analysis, game bootstrap |
| 03 | [**Sack Leverage**](reports/03-sack-leverage/) | Are all sacks equal, or does the down and distance decide how much a sack is worth? | Distance decides a sack's worth: 3rd-and-1-2 takes 2.03 expected points, 3rd-and-11+ only 1.18. At the same distance a third-down sack costs more than a second-down sack except at 11+ yards (-0.17, interval -0.26 to -0.07). | expected points, replication, game bootstrap, stability test |
| 04 | [**Luck Index**](reports/04-luck-index/) | How many wins does chance hand out, and do lucky wins carry over to the next year? | Fumble, field-goal and close-game luck do not repeat (year-to-year r = 0.04, 0.07, 0.06). | Pythagorean expectation, regression to the mean, year-to-year stability |
| 05 | [**Kickoff Value**](reports/05-kickoff-value/) | What did the new kickoff rule do to field position, and can kickers and returners be told apart under it? | The new kickoff brought returns back: 21% of kickoffs returned in 2023, 75% in 2025, and drives start 5.2 yards further up. | rule-change analysis, special teams, empirical Bayes, split-half reliability |
| 06 | [**Pass vs Run**](reports/06-pass-run/) | Passing has been more efficient for years. So why do teams still run, and does passing more make a team better? | Passing beat running on neutral early downs in 21 of 21 seasons. | EPA, pass rate over expected, team bootstrap |
| 07 | [**The Box-Score Tax**](reports/07-box-score-tax/) | Do NFL teams pay pass rushers more for sacks than sacks predict, when pressures predict future sacks better? | A sack beyond what pressures predict adds about \$0.57M a year to a veteran contract (778 contracts, 95% CI \$0.30-0.84M) and predicts 0.13 extra sacks the next year. | clustered OLS, player bootstrap, contract valuation, market pricing |
| 08 | [**The YAC Tax**](reports/08-yac-tax/) | Do teams pay receivers for yards after the catch that won't come back? | No YAC tax detected: \$4.83M per 100 future yards bought through YAC over expected vs \$4.57M through air yards (373 veteran WR/TE contracts). | Next Gen Stats, clustered OLS, player bootstrap, null result |
| 09 | [**Run Game Value**](reports/09-run-game-value/) | How much of a running back's production is his, and do contracts pay for that part? | Inconclusive on 160 contracts: I expected teams to pay blocked yards like the back's own, and the data neither shows that nor rules it out. Holding carries fixed, +1 yard over expected per carry adds \$3.06M a year vs \$2.21M for +1 expected yard per carry (160 contracts); per yard the gap is 2.54x but fades to 1.23x with workload controlled. | Next Gen Stats, clustered OLS, bootstrap, contract valuation, null result |
| 10 | [**Draft Value**](reports/10-draft-value/) | In rounds 3-7, which positions return the most value per pick, and are some positions drafted too late? | In rounds 3-7, linemen beat their slot in career AV (OT +29%, IOL +26%, IDL +21%, intervals clear of zero) but second-contract money does not clearly confirm it; the only clear money gap is running backs (-0.36 points of cap a year, -28% vs slot), and the two measures disagree most on quarterbacks and tight ends (rank r across 11 positions 0.18, 0.58 without quarterbacks). | pick-value curve, kernel smoothing, bootstrap, cross-validation, contract valuation |
| 11 | [**Turnovers Forced**](reports/11-turnovers-forced/) | Do defenses that force turnovers keep doing it, and does a takeaway-heavy year fool people? | Top-5 takeaway defenses keep 10% of their takeaway edge next year, but whether a takeaway year fools people is inconclusive: against same-points defenses their points allowed move -0.05 per game (95% interval -1.27 to +1.11), and my hypothesis predicts +0.46. | play-by-play, franchise bootstrap, clustered OLS, out-of-sample, inconclusive test |
| 12 | [**Backup QB Value**](reports/12-backup-qb-value/) | How many wins does a backup quarterback start cost, and what is a good backup worth in cap dollars? | A \$10M backup over a \$2M one saves about 0.05 wins a season (95% interval -0.007 to +0.087), worth \$0.4M to \$2.3M depending on the price per win: my bet that a good backup is underpriced insurance failed. | play-by-play, fixed effects, clustered OLS, franchise bootstrap, contract valuation, hypothesis failed |
| 13 | [**Metric Stability Atlas**](reports/13-metric-stability-atlas/) | Which team and player numbers can a club trust, and after how many games? | Offense numbers settle faster than defense numbers: offense EPA per play is half signal after 5.2 games (95% interval 4.4 to 6.4), defense EPA per play after 14.2 (11.8 to 18.2), and 16 of 36 team numbers are still less than half signal after a full season. | split-half reliability, regression to the mean, year-to-year stability, out-of-sample test, team bootstrap |
| 14 | [**Explosive Plays**](reports/14-explosive-plays/) | Are explosive plays a skill or luck, and what is one worth? | Explosive plays (a run of 10+ or a dropback of 20+ yards) are 9% of plays but carry 28% of the differences in net EPA per play between teams (95% interval 25% to 32%); one more explosive play a game than the opponent is worth 1.44 points of margin (1.24 to 1.71). | play-by-play, split-half reliability, year-to-year stability, variance decomposition, out-of-sample test, team bootstrap |
| 15 | [**Third Downs and the Red Zone**](reports/15-third-down-luck/) | Is beating expectation on third downs and in the red zone a skill a team keeps, or luck that fades? | Third downs over expected are about half skill: a team's split-half r is 0.32 (95% interval 0.25 to 0.37) and year to year 0.39, so a full season is 50% signal; red-zone TD rate over expected is mostly luck (split-half 0.15, a full season 27% signal), so my prior that both are mostly luck held for the red zone and failed for third downs. | logistic model, calibration, split-half reliability, empirical Bayes, out-of-sample test, franchise bootstrap |
| 16 | [**Two-Point Decisions**](reports/16-two-point-decisions/) | After a touchdown, when should a team go for two, and who loses win probability by getting it wrong? | Inconclusive: study 02's win-probability model is not precise enough at one-point steps to grade try calls. It charges 2,904 calls since 2018, 98% of the points for kicking, but 98% of all the points it charges sit on calls a smooth benchmark puts under a quarter of a point, so my bet that coaches kick too often is untested and the team card (odd vs even weeks r = 0.01, -0.09 to 0.10) does not rank anyone. | win probability, decision analysis, game bootstrap, Wilson intervals, out-of-sample test |
| 17 | [**Short Yardage**](reports/17-short-yardage/) | What is a quarterback sneak worth on 3rd and 4th and short, and is the Eagles' push sneak better than everyone else's? | On 3rd and 4th down with 1-2 yards to go, a quarterback sneak converts 82% in the same situations where a non-QB run converts 66% and a pass 59%: an edge of +16.6 points over the run (95% interval +14.6 to +18.8), 1,666 sneaks, 2018-2026. | play-by-play, standardized logit, game bootstrap, permutation test, win probability, hypothesis failed |
| 18 | [**Separation and CPOE**](reports/18-separation-cpoe/) | How much of a quarterback's CPOE is his receivers' separation, and is the tracking version of CPOE the better quarterback number? | Each yard of receiver separation at the catch point adds 3.8 points of CPOE (95% interval 3.5 to 4.1; 12,853 receiver-games, NFL Next Gen Stats tracking), but across quarterback-seasons his targets' separation explains 2.3% of box-score CPOE and nothing out of sample (R² -0.037). | Next Gen Stats tracking, CPOE, variance decomposition, year-to-year stability, out-of-sample test, player bootstrap, hypothesis failed |
| 19 | [**Play Action and Motion**](reports/19-play-action-motion/) | Are play action and pre-snap motion worth it with the situation held fixed, do they hold when used more, and does play action need the run? | Play action adds +0.047 EPA per dropback (95% interval +0.025 to +0.070; 18,415 fakes since 2022) once the situation, quarterback and defense are held fixed, 52% of its raw edge; the gain is big plays, with more sacks. | FTN charting, EPA, fixed effects, clustered errors, out-of-sample test, diminishing returns |
| 20 | [**Coaching Changes**](reports/20-coaching-changes/) | Does a new head coach make a team better, or was it due to bounce back anyway, and do clubs fire coaches for bad luck? | Teams that changed head coaches gained 1.7 wins the next season, but teams with the same record that kept theirs gained about as much: the new coach's share is -0.03 (-0.52 to +0.56) wins per 17 games (164 changes, 2002-2025). | matched controls, regression to the mean, franchise bootstrap, out-of-sample test, Pythagorean wins |

<table>
<tr><td width="25%" valign="top"><a href="reports/01-flag-audit/"><img src="reports/01-flag-audit/home_edge.png" width="100%"></a><br><sub><b>01 Flag Audit</b></sub></td><td width="25%" valign="top"><a href="reports/02-fourth-down-bot/"><img src="reports/02-fourth-down-bot/go_rate_trend.png" width="100%"></a><br><sub><b>02 Fourth-Down Bot</b></sub></td><td width="25%" valign="top"><a href="reports/03-sack-leverage/"><img src="reports/03-sack-leverage/epa_per_sack.png" width="100%"></a><br><sub><b>03 Sack Leverage</b></sub></td><td width="25%" valign="top"><a href="reports/04-luck-index/"><img src="reports/04-luck-index/luck_regression.png" width="100%"></a><br><sub><b>04 Luck Index</b></sub></td></tr>
<tr><td width="25%" valign="top"><a href="reports/05-kickoff-value/"><img src="reports/05-kickoff-value/kickoff_era.png" width="100%"></a><br><sub><b>05 Kickoff Value</b></sub></td><td width="25%" valign="top"><a href="reports/06-pass-run/"><img src="reports/06-pass-run/epa_pass_vs_run.png" width="100%"></a><br><sub><b>06 Pass vs Run</b></sub></td><td width="25%" valign="top"><a href="reports/07-box-score-tax/"><img src="reports/07-box-score-tax/sack_tax.png" width="100%"></a><br><sub><b>07 The Box-Score Tax</b></sub></td><td width="25%" valign="top"><a href="reports/08-yac-tax/"><img src="reports/08-yac-tax/yac_tax.png" width="100%"></a><br><sub><b>08 The YAC Tax</b></sub></td></tr>
<tr><td width="25%" valign="top"><a href="reports/09-run-game-value/"><img src="reports/09-run-game-value/rb_price.png" width="100%"></a><br><sub><b>09 Run Game Value</b></sub></td><td width="25%" valign="top"><a href="reports/10-draft-value/"><img src="reports/10-draft-value/gm_one_page.png" width="100%"></a><br><sub><b>10 Draft Value</b></sub></td><td width="25%" valign="top"><a href="reports/11-turnovers-forced/"><img src="reports/11-turnovers-forced/stability.png" width="100%"></a><br><sub><b>11 Turnovers Forced</b></sub></td><td width="25%" valign="top"><a href="reports/12-backup-qb-value/"><img src="reports/12-backup-qb-value/two_vs_ten.png" width="100%"></a><br><sub><b>12 Backup QB Value</b></sub></td></tr>
<tr><td width="25%" valign="top"><a href="reports/13-metric-stability-atlas/"><img src="reports/13-metric-stability-atlas/team_atlas.png" width="100%"></a><br><sub><b>13 Metric Stability Atlas</b></sub></td><td width="25%" valign="top"><a href="reports/14-explosive-plays/"><img src="reports/14-explosive-plays/value_share.png" width="100%"></a><br><sub><b>14 Explosive Plays</b></sub></td><td width="25%" valign="top"><a href="reports/15-third-down-luck/"><img src="reports/15-third-down-luck/repeatability.png" width="100%"></a><br><sub><b>15 Third Downs and the Red Zone</b></sub></td><td width="25%" valign="top"><a href="reports/16-two-point-decisions/"><img src="reports/16-two-point-decisions/call_sheet.png" width="100%"></a><br><sub><b>16 Two-Point Decisions</b></sub></td></tr>
<tr><td width="25%" valign="top"><a href="reports/17-short-yardage/"><img src="reports/17-short-yardage/conversion_by_play_type.png" width="100%"></a><br><sub><b>17 Short Yardage</b></sub></td><td width="25%" valign="top"><a href="reports/18-separation-cpoe/"><img src="reports/18-separation-cpoe/two_cpoe.png" width="100%"></a><br><sub><b>18 Separation and CPOE</b></sub></td><td width="25%" valign="top"><a href="reports/19-play-action-motion/"><img src="reports/19-play-action-motion/edges.png" width="100%"></a><br><sub><b>19 Play Action and Motion</b></sub></td><td width="25%" valign="top"><a href="reports/20-coaching-changes/"><img src="reports/20-coaching-changes/bounce.png" width="100%"></a><br><sub><b>20 Coaching Changes</b></sub></td></tr>
</table>

## 2026 in-season snippets

Twelve quick charts on the season in progress, through Weeks 1-16: QB, running back, receiver, pass rusher, defense, kicker and team views. [See them all](reports/2026-in-season-snippets/). **Hover for the breakdown:** the [interactive version](https://iforsurei.github.io/NFL-Analytics/snippets.html) opens every player's and team's numbers by down, by depth and week by week.

<table><tr><td width="33%"><a href="reports/2026-in-season-snippets/"><img src="reports/2026-in-season-snippets/qb_epa_cpoe.png" width="100%"></a></td><td width="33%"><a href="reports/2026-in-season-snippets/"><img src="reports/2026-in-season-snippets/team_tiers.png" width="100%"></a></td><td width="33%"><a href="reports/2026-in-season-snippets/"><img src="reports/2026-in-season-snippets/early_down_proe.png" width="100%"></a></td></tr><tr><td width="33%"><a href="reports/2026-in-season-snippets/"><img src="reports/2026-in-season-snippets/receiver_share.png" width="100%"></a></td><td width="33%"><a href="reports/2026-in-season-snippets/"><img src="reports/2026-in-season-snippets/rb_success.png" width="100%"></a></td><td width="33%"><a href="reports/2026-in-season-snippets/"><img src="reports/2026-in-season-snippets/defense_pressure.png" width="100%"></a></td></tr></table>

## 2026 weekly database

Every 2026 game as rows (2,654 team-games since 2022 and 4,687 player-games this season), rebuilt every week through Weeks 1-16, with explosive plays, red-zone touchdown rate, third downs over expected and recent form. First I test what repeats: offensive EPA per play splits at r = 0.64 between halves of a season, red-zone touchdown rate at r = 0.06, and the season to date predicts the next four weeks better than the last four do (r = 0.46 vs 0.38). Playoff odds for every team come from 10,000 simulated finishes a week, checked on 2022-25. [See the tables and leaderboards](reports/2026-weekly-database/).

<table><tr><td width="33%"><a href="reports/2026-weekly-database/"><img src="reports/2026-weekly-database/playoff_odds.png" width="100%"></a></td><td width="33%"><a href="reports/2026-weekly-database/"><img src="reports/2026-weekly-database/what_repeats.png" width="100%"></a></td><td width="33%"><a href="reports/2026-weekly-database/"><img src="reports/2026-weekly-database/recent_form.png" width="100%"></a></td></tr></table>

## Draft board: 2027 quarterbacks

[**Drew Mestemaker, QB, Oklahoma State: is he QB1?**](reports/draft-2027-drew-mestemaker/) NFL scouts have him first. Through 12 games he has 3,926 yards and 34 touchdowns, but against what his opponents allow he is +20.5 rating points over expected, #5 of 7 in the class and below the first-round median (+42.4). The evaluation uses twelve-game comparisons with every first-round quarterback since 2021, an opponent adjustment, base rates (6 of 17 quarterbacks with a rating like his went in round 1) and a test of which numbers repeat.

<p align="center"><a href="reports/draft-2027-drew-mestemaker/"><img src="reports/draft-2027-drew-mestemaker/opponent_adjusted.png" width="720"></a></p>

<a id="what-a-club-gets"></a>
## What a club gets

| Department | Question it answers | Study |
|---|---|---|
| Head coach and game management | Go, kick or punt on this fourth down? | [02 Fourth-Down Bot](reports/02-fourth-down-bot/) |
| Pro personnel and free agency | Are pass rushers, receivers and running backs priced for what repeats? Who to target in free agency? | [07 Box-Score Tax](reports/07-box-score-tax/), [08 YAC Tax](reports/08-yac-tax/), [09 Run Game Value](reports/09-run-game-value/) |
| Defensive staff | When is a sack worth the most? Are our takeaways a skill or a hot streak? | [03 Sack Leverage](reports/03-sack-leverage/), [11 Turnovers Forced](reports/11-turnovers-forced/) |
| Offensive staff | Should we pass more on early downs? | [06 Pass vs Run](reports/06-pass-run/) |
| Special teams | What is a kickoff worth under the new rule, and can returners or kickers be told apart yet? | [05 Kickoff Value](reports/05-kickoff-value/) |
| Front office and ownership | How much of our record will carry over, and how much was the bounces? | [04 Luck Index](reports/04-luck-index/) |
| Pro personnel and cap planning | What is a backup quarterback worth, and which teams are most exposed if the starter goes down? | [12 Backup QB Value](reports/12-backup-qb-value/) |
| Game prep | What does this crew call, and where does the road flag gap sit? | [01 Flag Audit](reports/01-flag-audit/) |
| College scouting and the draft room | In rounds 3-7, which positions return more than their slot, and on which measure? | [10 Draft Value](reports/10-draft-value/) |
| Every department | Which of this week's numbers can we trust, and how far should we regress the rest? | [13 Metric Stability Atlas](reports/13-metric-stability-atlas/) |
| Offensive staff, pro personnel and pro scouting | Are explosive plays a skill a team keeps, what is one worth, and should they change a forecast? | [14 Explosive Plays](reports/14-explosive-plays/) |
| Pro scouting, self-scout and front office | Is a team's third-down and red-zone success a trait or a streak, and how much of it will last? | [15 Third Downs and the Red Zone](reports/15-third-down-luck/) |
| Head coach and offensive staff | Is a quarterback sneak worth calling on 3rd and 4th and short, and how does it move the fourth-down chart? | [17 Short Yardage](reports/17-short-yardage/) |
| Quarterback evaluation, pro scouting and the draft room | How much of a quarterback's CPOE is his receivers getting open, and should we judge him on the box-score or the tracking version? | [18 Separation and CPOE](reports/18-separation-cpoe/) |
| Offensive coordinator and self-scout | Should we fake and move more, and do we need to run well first? | [19 Play Action and Motion](reports/19-play-action-motion/) |
| Ownership and front office | Will a new head coach make us better, or is the bounce coming anyway? | [20 Coaching Changes](reports/20-coaching-changes/) |

<a id="how-i-work"></a>
## How I work

Every study follows the same [report standard](docs/report-standard.md), modeled on how Big Data Bowl entries, Open Source Football articles and the nflverse model write-ups are built:

1. **A question first,** stated before the data, with prior public work credited.
2. **Stability before value.** A stat has to repeat before it can be called a skill or priced.
3. **Validation in the open:** out-of-sample tests, calibration, bootstraps, clustered standard errors and robustness tables.
4. **Results under headings that state the finding,** each with its figure.
5. **What a club does with it,** limitations and next steps on every page.
6. **Reproducible:** one command re-downloads the data and rebuilds the studies, charts and pages; `pytest` (run by GitHub Actions on every change, Python 3.10 and 3.12) tests the model and study logic on small made-up tables, checks that saved results are internally consistent, and checks that every page meets the standard. The tests do not prove a finding is right.

**Techniques used here:** gradient-boosted win probability with monotone constraints; decision analysis; expected points (EPA); empirical-Bayes shrinkage and Wilson intervals; split-half and year-to-year reliability with regression constants (Spearman-Brown); OLS with player-clustered standard errors; bootstrap resampling; Pythagorean expectation; contract valuation in cap-share terms; DuckDB SQL.

<a id="under-the-hood"></a>
## Under the hood

```mermaid
flowchart LR
    A[nflverse data<br>play-by-play, NGS, PFR,<br>Over The Cap, snaps] --> B[nflan library<br>loaders, WP model,<br>4th-down bot, stats]
    B --> C[projects/<br>one script per study]
    C --> D[reports/<br>findings.json, CSVs, charts]
    D --> E[scripts/build_readmes.py<br>scripts/build_figures.py]
    E --> F[README pages]
    B --> G[pytest<br>logic tests on made-up data,<br>consistency and page checks]
    D --> G
```

```
nflan/          library: data loading, win-probability model, 4th-down bot, penalty and stats helpers (unit-tested in tests/)
projects/       one script per study (python -m projects.<name>)
reports/        each study's write-up, figures, CSV outputs and findings.json
sql/            DuckDB queries answering the same questions straight from the parquet files
scripts/        update.py (weekly refresh), build_readmes.py, build_figures.py, report_meta.py
tests/          logic tests on made-up data, consistency checks on saved results, page-standard checks
docs/           report standard, glossary, data dictionary, inspiration notes
assets/         banner and at-a-glance figure
```

### Reproduce

```bash
pip install -r requirements.txt
python scripts/update.py          # downloads nflverse data (about 400 MB), runs every study, figures, tests and READMEs (the fourth-down bootstrap takes a while)
pytest -q
```

Each study also runs alone, for example `python -m projects.fourth_down_bot`.

## Data, glossary and credit

- Data: [nflverse](https://github.com/nflverse/nflverse-data) (CC-BY 4.0): play-by-play with nflfastR's EPA and win-probability models, officials, NFL Next Gen Stats, Pro Football Reference advanced stats, snap counts and Over The Cap contracts. See the [data dictionary](docs/data-dictionary.md).
- Terms used on these pages (EPA, WP, Brier score, PROE, clustered standard errors and more): [glossary](docs/glossary.md).
- Fourth-down method: the public idea behind [nfl4th](https://github.com/nflverse/nfl4th) by Ben Baldwin, rebuilt from scratch in Python.
- Inspiration: **Michael MacKelvie** (data storytelling) and **Brett Kollmann** (film plus numbers); each report links the video that started it. Notes in [`docs/inspiration.md`](docs/inspiration.md).
- All analysis, and any mistakes, are mine.

## Changelog

- 2026-12-31: Study 19 Play Action and Motion (`projects/play_action_motion.py`), on FTN charting joined to every run and dropback since 2022 (162,992 plays, 2026 through Week 16). Play action adds +0.047 EPA per dropback (95% interval +0.025 to +0.070) with the situation, quarterback and defense held fixed, about half its raw edge (+0.091), so my bet that it keeps most of it mostly failed. It buys 20-yard plays (+4.4 points) at the cost of sacks (+1.4) and a little success rate (-1.0), and the clearest edge is on first down. Motion before or at the snap is worth nothing I can measure (-0.009 on dropbacks, -0.005 on runs), while its use went from 37% of plays to 58%. A good run game is not needed (+0.0005 per 0.05 EPA per run, -0.015 to +0.016). I found no sign that heavy users get less per fake, but that interval (-0.036 to +0.043 per 10 points of use) is too wide to call it flat. Held out, the edge is +0.071 on 2022-2023 and +0.034 on 2024-2026, and 2026 alone is -0.003, which I flag as a warning. FTN did not record play action on 2022 scrambles, so those are out. Data: nflverse play-by-play, FTN Data via nflverse and participation, pulled 2027-01-01 UTC. `nflan/plot.py` takes side-by-side panels; the monthly rebuild now refreshes the FTN files. 10 new tests.
- 2027-01-01: January full rebuild through Week 16: all nineteen studies, the snippets, the weekly database, the interactive page, the figures and the READMEs (41,761 regular-season plays in the snippets, weeks 1-16; nflverse play-by-play pulled 2027-01-02 UTC; every season downloaded again). Week 17 had one game played and is left out. The snippet leaders are the ones in the Dec. 29 entry; nflverse's small corrections move a few third decimals. What moved in the studies: the road-flag gap since 2023 averages 0.02 a game (was 0.01); luckiest records are now BUF, DEN and DET, unluckiest HOU, MIA and DAL (study 04); DEN, HOU and BAL are charged the most by the fourth-down bot (was NYJ, BAL and LA; still a description, not a ranking); DAL, LAC and HOU lead the backup-quarterback exposure chart, and with two games left the most any team stands to lose is about 0.05 wins. Study 10 changed most for an update this small: Pro Football Reference's career values moved with the season, so receivers and tackles no longer survive the eleven-position correction (4 of 11 positions do, was 6), and no first-round position clearly beats its slot (interior linemen now -0.2 to +15.0). That sentence on the page now reads from the data. Fixed: (1) a rebuild in the middle of a week labelled studies "through Week 17" on one game, so the loader now cuts an unfinished week (tested); (2) study 17 said a sneak clears the win-probability break-even "anywhere on the field" because it reported only the deepest clear spot; it now counts yard lines (a league sneak clears it at 58 of 99, a run at 25) and says that line is jagged and moves between builds; (3) study 12 treats a team as already on its backup when the news check says its starter is out, whatever the depth chart or the start count says (NE, NYG, BAL), and its legend no longer claims a higher rate when the two rates are equal. I rechecked study 12's quarterback notes against the Week 17 injury reports and added a contract note for Tank Bigsby in study 09. No model or grade was changed. 194 tests pass.
- 2027-01-01: Study 20 Coaching Changes (`projects/coaching_changes.py`): all 174 head-coaching changes from 2002 to 2026 (opening-day coach in the nflverse schedules), the 164 with a finished first season matched to teams with the same record and point margin that kept their coach. Teams with a new coach gain 1.7 wins the next year, and so do their matches: what is left for the coach is -0.03 wins per 17 games (95% interval -0.52 to +0.56), +0.27 in year 2 and -0.08 in year 3. No kind of hire separates (first-time minus second-chance +0.47, -0.50 to +1.40; offense minus defense +0.43, -0.76 to +1.67), and knowing about the change does not improve a forecast of 2014-2025 seasons. Clubs put 86% as much weight on a win of luck as on an earned one when they fire a coach (53% to 122%); 21 of 152 firings followed a record two or more wins worse than the scoring. The study would reliably see an effect of about 0.8 wins a year, so it rules out a large average gain, not a small one. The 2026 class is 0.8 wins behind the bounce through Week 16, and I found no announced 2027 opening when I checked on Jan. 1. How coaches left and which side of the ball they came from are my own coding, shipped in `hires.csv`. 10 new tests. Data: nflverse schedules and play-by-play, pulled 2027-01-02 UTC.

Full history: [LOG.md](LOG.md). Data refreshes weekly in season (last: December 29, 2026, through the latest completed week of 2026).

## License and citation

© 2026 Dylan Fanelli. All rights reserved. The code, reports and figures may be viewed here; they may not be copied, modified or used without written permission. See [LICENSE](LICENSE). To cite this work, use the **Cite this repository** button (from [CITATION.cff](CITATION.cff)).

<a id="about"></a>
## About

<table>
<tr>
<td width="32%" valign="top"><img src="assets/img/about-nfl.jpg" width="100%" alt="Dylan Fanelli at the NFL offices in New York City"><br><sub>At the NFL offices in New York City</sub></td>
<td valign="top">

Dylan Fanelli, M.S. Sport Management candidate at UMass Amherst (Mark H. McCormack Department). I am building this portfolio to show proficiency in NFL statistics and sabermetrics-style analysis.

I also keep a [baseball analytics portfolio](https://github.com/IForSureI/Dylan-Fanelli-Baseball-Analytics-Portfolio). [LinkedIn](https://www.linkedin.com/in/dylanfanelli/)

<sub>Photos are my own.</sub>

</td>
</tr>
</table>
