-- Women's share of non-managers, of promotions into management, and of managers, by industry.
WITH totals AS (
  SELECT e.industry,
         SUM(CASE WHEN w.level = 'Non-manager' THEN w.headcount END) AS non_managers,
         SUM(CASE WHEN w.level = 'Non-manager' AND w.gender = 'Women' THEN w.headcount END) AS women_non_managers,
         SUM(w.promoted_to_manager) AS promoted,
         SUM(CASE WHEN w.gender = 'Women' THEN w.promoted_to_manager END) AS women_promoted,
         SUM(CASE WHEN w.level = 'Manager' THEN w.headcount END) AS managers,
         SUM(CASE WHEN w.level = 'Manager' AND w.gender = 'Women' THEN w.headcount END) AS women_managers
  FROM workforce w
  JOIN employers e USING (employer_abn)
  GROUP BY e.industry
)
SELECT industry,
       ROUND(100.0 * women_non_managers / non_managers, 1) AS women_pct_of_non_managers,
       ROUND(100.0 * women_promoted / promoted, 1) AS women_pct_of_promotions,
       ROUND(100.0 * women_managers / managers, 1) AS women_pct_of_managers,
       ROUND(100.0 * women_managers / managers - 100.0 * women_non_managers / non_managers, 1) AS gap_points
FROM totals
ORDER BY gap_points;
