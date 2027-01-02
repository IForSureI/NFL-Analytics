# Data dictionary

All data is public and loaded by `nflan/data.py` from the [nflverse data releases](https://github.com/nflverse/nflverse-data) (CC-BY 4.0). Raw files cache to `data/raw/` (not committed; about 400 MB).

## Sources

| Source | nflverse release | Seasons used | Used in |
|---|---|---|---|
| Play-by-play (with nflfastR EPA, WP, xpass) | `pbp` | 2006-present | 01-06, 09 |
| Schedules (scores, opening-day coach, starting quarterback) | `schedules` | 1999-present | 20, weekly database |
| Officials | `officials` | 2016-present | 01 |
| Pro Football Reference advanced defense | `pfr_advstats` (def) | 2018-present | 07 |
| NFL Next Gen Stats receiving | `nextgen_stats` (receiving) | 2016-present | 08, 18 |
| NFL Next Gen Stats passing (expected completion, CPOE, aggressiveness) | `nextgen_stats` (passing) | 2016-present | 18 |
| NFL Next Gen Stats rushing | `nextgen_stats` (rushing; RYOE from 2018) | 2018-present | 09 |
| Snap counts | `snap_counts` | 2018-present (2013-2024 in 10) | 07, 08, 09, 10 |
| Over The Cap contracts | `contracts` | deals signed 2019-2026 (2013-2026 in 10) | 07, 08, 09, 10 |
| Draft picks (Pro Football Reference draft tables) | `draft_picks` | drafts 2006-2021 | 10 |
| Players (ID crosswalk) | `players` | | 07, 08, 09, 10 |

## Key play-by-play columns

| Column | Meaning |
|---|---|
| `epa` | Expected points added on the play |
| `wp`, `vegas_wp` | nflfastR win probability without and with the point spread |
| `xpass` | Probability the play is a dropback given the situation |
| `pass`, `rush`, `qb_dropback`, `sack` | Play-type flags (dropbacks include sacks and scrambles) |
| `down`, `ydstogo`, `yardline_100` | Down, distance, yards from the opponent's end zone |
| `series_success` | The series earned a first down or touchdown |
| `penalty_type`, `penalty_team` | Accepted penalty and the team flagged |
| `fourth_down_converted`, `field_goal_result`, `punt_attempt` | Fourth-down outcomes |

## Output conventions

- Every study writes `reports/NN-slug/findings.json`: every number quoted in that study's README.
- CSVs use one row per player-season, team-season or season, with the season as an integer column.
- Dollars are millions in 2026 cap terms (cap $301.2M) unless the column says otherwise.
- Player names follow the source (nflverse abbreviations in play-by-play, full names from PFR and Over The Cap).

## Draft-pick columns used in study 10

| Column | Meaning |
|---|---|
| `season`, `round`, `pick`, `team` | Draft year, round, overall pick, drafting team |
| `position` | Position listed at the draft (PFR); generic labels (DB, LB, OLB, DE, DL, OL) are split with Over The Cap |
| `w_av` | Weighted career Approximate Value: 100% of the best season, 95% of the second best, and so on; empty for a pick who never played |
| `dr_av` | Approximate Value earned for the drafting team |
| `seasons_started` | Seasons as his team's primary starter at his position |
| `games`, `probowls`, `allpro` | Games played, Pro Bowls, first-team All-Pro selections |

## FTN charting columns used in study 19

| Column | Meaning |
|---|---|
| `is_play_action`, `is_motion` | A play fake on a dropback; motion before or at the snap |
| `is_rpo`, `is_screen_pass`, `is_trick_play` | Run-pass option, screen pass, trick play |
| `qb_location` | Quarterback at the snap: `U` under center, `S` shotgun, `P` pistol |
| `offense_personnel` | Players by position on the field (nflverse participation, posted after the season) |
