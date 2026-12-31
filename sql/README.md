# SQL versions

The same questions, answered in plain SQL with [DuckDB](https://duckdb.org) straight from the nflverse parquet files
(`data/raw/pbp_<season>.parquet`, downloaded by `scripts/update.py`). Run one with:

```bash
python scripts/run_sql.py sql/01_home_flag_edge.sql
```

`05_weekly_form.sql` reads the weekly database instead (`reports/2026-weekly-database/team_week.csv`, written by
`projects/weekly_db.py`): each team's season-to-date and last-four-week net EPA per play, explosive-play rate, red-zone
touchdown rate, third downs over expected and turnover margin.

```bash
python scripts/run_sql.py sql/05_weekly_form.sql
```

`06_playoff_odds.sql` reads the weekly database's `playoff_odds.csv`: every team's current playoff, division, bye and
Super Bowl odds, with the change in playoff odds from a week earlier.
