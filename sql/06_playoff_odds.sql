-- Current playoff odds for every team, with the change from a week earlier, from the weekly database.
-- playoff_odds.csv is written by projects/weekly_db.py (one row per team per completed week).
WITH o AS (
    SELECT * FROM read_csv_auto('reports/2026-weekly-database/playoff_odds.csv')
),
wk AS (SELECT max(week) AS w FROM o)
SELECT now.conference,
       now.team,
       now.wins || '-' || now.losses || CASE WHEN now.ties > 0 THEN '-' || now.ties ELSE '' END AS record,
       round(now.rating_points, 1)                      AS rating_points,
       round(now.expected_wins, 1)                      AS expected_wins,
       round(100 * now.playoff, 1)                      AS playoff_pct,
       round(100 * (now.playoff - before.playoff), 1)   AS change,
       round(100 * now.division_title, 1)               AS division_pct,
       round(100 * now.bye, 1)                          AS bye_pct,
       round(100 * now.super_bowl, 1)                   AS super_bowl_pct
FROM o AS now
JOIN wk ON now.week = wk.w
LEFT JOIN o AS before ON before.team = now.team AND before.week = wk.w - 1
ORDER BY now.conference, now.playoff DESC, now.super_bowl DESC;
