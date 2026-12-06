-- Lightning shooting % vs an era-adjusted, regressed career expectation (12/5 exploration). Run in the practice shell.
-- grp: D vs forwards. Past seasons rescaled to this season's league rate for the group; then 375 shots of league average added.
WITH s AS (SELECT *, CASE WHEN position = 'D' THEN 'D' ELSE 'F' END AS grp FROM nhl_skaters),
lg AS (SELECT season, grp, SUM(goals) * 1.0 / SUM(shots) AS r FROM s GROUP BY season, grp),
past AS (
  SELECT s.player_id, SUM(s.shots) AS shots, SUM(s.goals) AS g, SUM(s.goals * (ln.r / l.r)) AS g_adj
  FROM s JOIN lg AS l  ON l.season = s.season AND l.grp = s.grp
         JOIN lg AS ln ON ln.season = '2026-27' AND ln.grp = s.grp
  WHERE s.season < '2026-27' GROUP BY s.player_id)
SELECT n.name, n.position, n.gp, n.goals, n.shots,
       ROUND(100.0 * n.goals / n.shots, 1)                            AS sh_now,
       ROUND(100.0 * p.g / p.shots, 1)                                AS sh_career_raw,
       ROUND(100.0 * p.g_adj / p.shots, 1)                            AS sh_career_era_adj,
       p.shots                                                        AS career_shots,
       ROUND(100.0 * (p.g_adj + 375 * ln.r) / (p.shots + 375), 1)     AS sh_expected,
       ROUND(n.goals - n.shots * (p.g_adj + 375 * ln.r) / (p.shots + 375), 1) AS goals_vs_expected
FROM s AS n JOIN past AS p USING (player_id) JOIN lg AS ln ON ln.season = '2026-27' AND ln.grp = n.grp
WHERE n.season = '2026-27' AND n.teams LIKE '%TBL%' AND n.shots >= 20
ORDER BY goals_vs_expected DESC;
