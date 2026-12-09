-- Season to date vs the last four weeks, every team, from the weekly database.
-- team_week.csv is written by projects/weekly_db.py (one row per team per game).
-- Net EPA per play = offense EPA per play minus defense EPA per play allowed.
WITH tw AS (
    SELECT * FROM read_csv_auto('reports/2026-weekly-database/team_week.csv')
    WHERE season = (SELECT max(season) FROM read_csv_auto('reports/2026-weekly-database/team_week.csv'))
),
last_week AS (SELECT max(week) AS w FROM tw),
agg AS (
    SELECT team,
           count(*)                                                       AS games,
           sum(epa) / sum(plays) - sum(def_epa) / sum(def_plays)          AS net_epa_season,
           sum(explosive) / sum(plays)                                    AS explosive_rate,
           sum(rz_td) / nullif(sum(rz_trips), 0)                          AS rz_td_rate,
           (sum(third_conv) - sum(third_xconv)) / sum(third_att)          AS third_down_oe,
           (sum(def_turnovers) - sum(turnovers)) / count(*)               AS turnover_margin_pg
    FROM tw GROUP BY team
),
recent AS (
    SELECT team, sum(epa) / sum(plays) - sum(def_epa) / sum(def_plays) AS net_epa_last4
    FROM tw, last_week WHERE week > last_week.w - 4 GROUP BY team
)
SELECT agg.team, games,
       round(net_epa_season, 3)                 AS net_epa_season,
       round(net_epa_last4, 3)                  AS net_epa_last4,
       round(net_epa_last4 - net_epa_season, 3) AS change,
       round(100 * explosive_rate, 1)           AS explosive_pct,
       round(100 * rz_td_rate, 1)               AS rz_td_pct,
       round(100 * third_down_oe, 1)            AS third_oe_per_100,
       round(turnover_margin_pg, 2)             AS turnover_margin_pg
FROM agg JOIN recent USING (team)
ORDER BY net_epa_season DESC;
