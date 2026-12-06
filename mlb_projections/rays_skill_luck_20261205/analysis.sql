-- MLB skill vs luck + Rays 2026 luck table. DuckDB syntax. Reads the CSVs directly (works in the CLI or via the practice DB tables of the same names).
-- Same numbers as analysis.py (checked). Change the 300 below to try 200/400/500.

-- 0. One row per player-season with the rates. 2020 (60 games) dropped, so no pair crosses it.
CREATE OR REPLACE TEMP VIEW pa_rates AS
SELECT h.season, h.player_id, h.name, h.team, h.pa,
       h.so * 1.0 / h.pa                                       AS k_rate,
       h.bb * 1.0 / h.pa                                       AS bb_rate,
       (h.doubles + 2*h.triples + 3*h.hr) * 1.0 / h.ab         AS iso,
       h.hr * 1.0 / h.pa                                       AS hr_pa,
       (h.h - h.hr) * 1.0 / (h.ab - h.so - h.hr + h.sf)        AS babip,
       s.woba, s.xwoba, s.woba - s.xwoba                       AS gap
FROM read_csv_auto('~/sql_practice/mlb/mlb_hitting.csv') h
JOIN read_csv_auto('~/sql_practice/mlb/savant_expected.csv') s
  ON s.season = h.season AND s.player_id = h.player_id
WHERE h.season <> 2020;

-- 1. Year-to-year correlation: self-join on season + 1 (same player, consecutive seasons), both seasons >= 300 PA.
SELECT COUNT(*)                     AS pairs,
       CORR(a.k_rate,  b.k_rate)    AS r_k,
       CORR(a.bb_rate, b.bb_rate)   AS r_bb,
       CORR(a.iso,     b.iso)       AS r_iso,
       CORR(a.hr_pa,   b.hr_pa)     AS r_hr_pa,
       CORR(a.babip,   b.babip)     AS r_babip,
       CORR(a.woba,    b.woba)      AS r_woba,
       CORR(a.xwoba,   b.xwoba)     AS r_xwoba,
       CORR(a.gap,     b.gap)       AS r_gap
FROM pa_rates a
JOIN pa_rates b ON b.player_id = a.player_id AND b.season = a.season + 1
WHERE a.pa >= 300 AND b.pa >= 300;

-- 1b. Cutoff sensitivity in one query: one row per cutoff.
SELECT cut,
       COUNT(*)                   AS pairs,
       ROUND(CORR(a.k_rate,  b.k_rate), 2)  AS r_k,
       ROUND(CORR(a.bb_rate, b.bb_rate), 2) AS r_bb,
       ROUND(CORR(a.iso,     b.iso), 2)     AS r_iso,
       ROUND(CORR(a.hr_pa,   b.hr_pa), 2)   AS r_hr_pa,
       ROUND(CORR(a.babip,   b.babip), 2)   AS r_babip,
       ROUND(CORR(a.woba,    b.woba), 2)    AS r_woba,
       ROUND(CORR(a.xwoba,   b.xwoba), 2)   AS r_xwoba,
       ROUND(CORR(a.gap,     b.gap), 2)     AS r_gap
FROM pa_rates a
JOIN pa_rates b ON b.player_id = a.player_id AND b.season = a.season + 1
CROSS JOIN (VALUES (200), (300), (400), (500)) AS c(cut)
WHERE a.pa >= cut AND b.pa >= cut
GROUP BY cut ORDER BY cut;

-- 2. Does xwOBA this year predict wOBA next year better than wOBA does? (300 PA both years)
-- r, raw RMSE (use the stat as the forecast), and RMSE after a straight-line fit (REGR_SLOPE / REGR_INTERCEPT, in-sample).
WITH pr AS (
  SELECT a.woba AS w, a.xwoba AS x, b.woba AS y
  FROM pa_rates a JOIN pa_rates b ON b.player_id = a.player_id AND b.season = a.season + 1
  WHERE a.pa >= 300 AND b.pa >= 300
), fit AS (
  SELECT REGR_SLOPE(y, w) AS sw, REGR_INTERCEPT(y, w) AS iw,
         REGR_SLOPE(y, x) AS sx, REGR_INTERCEPT(y, x) AS ix
  FROM pr
)
SELECT COUNT(*)                                        AS pairs,
       CORR(w, y)                                      AS r_woba,
       CORR(x, y)                                      AS r_xwoba,
       SQRT(AVG(POWER(w - y, 2)))                      AS rmse_woba_raw,
       SQRT(AVG(POWER(x - y, 2)))                      AS rmse_xwoba_raw,
       SQRT(AVG(POWER(sw*w + iw - y, 2)))              AS rmse_woba_fit,
       SQRT(AVG(POWER(sx*x + ix - y, 2)))              AS rmse_xwoba_fit
FROM pr, fit;

-- 3. Gap quintiles (300 PA both years): do lucky hitters fall next year?
WITH pr AS (
  SELECT a.gap, b.woba - a.woba AS next_change,
         NTILE(5) OVER (ORDER BY a.gap) AS q
  FROM pa_rates a JOIN pa_rates b ON b.player_id = a.player_id AND b.season = a.season + 1
  WHERE a.pa >= 300 AND b.pa >= 300
)
SELECT q, COUNT(*) AS n, ROUND(AVG(gap), 3) AS avg_gap, ROUND(AVG(next_change), 3) AS avg_next_change
FROM pr GROUP BY q ORDER BY q;

-- 4. Rays 2026 luck table: hitters with 150+ PA on the Rays-only rows.
-- (Players traded in mid-season show team '2TM' and need the MLB Stats API; see RESULTS.md.)
WITH career AS (
  SELECT player_id,
         SUM(h - hr) * 1.0 / SUM(ab - so - hr + sf) AS career_babip,
         SUM(pa) AS career_pa
  FROM read_csv_auto('~/sql_practice/mlb/mlb_hitting.csv')
  WHERE season < 2026 AND season <> 2020
  GROUP BY player_id
)
SELECT r.name, r.pa,
       ROUND(r.woba, 3) AS woba, ROUND(r.xwoba, 3) AS xwoba, ROUND(r.gap, 3) AS gap,
       ROUND(r.babip, 3) AS babip, ROUND(c.career_babip, 3) AS career_babip, c.career_pa,
       ROUND(100*(r.k_rate  - p.k_rate), 1)  AS k_pct_change_vs_2025,
       ROUND(100*(r.bb_rate - p.bb_rate), 1) AS bb_pct_change_vs_2025
FROM pa_rates r
LEFT JOIN career c ON c.player_id = r.player_id
LEFT JOIN pa_rates p ON p.player_id = r.player_id AND p.season = 2025 AND p.pa >= 100
WHERE r.season = 2026 AND r.team = 'Tampa Bay Rays' AND r.pa >= 150
ORDER BY r.gap DESC;
