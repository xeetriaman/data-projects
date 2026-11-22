-- Resignations per 100 employees by industry and gender, ranked by the gap between women and men.
WITH rates AS (
  SELECT e.industry,
         100.0 * SUM(CASE WHEN w.gender = 'Women' THEN w.resignations END)
               / SUM(CASE WHEN w.gender = 'Women' THEN w.headcount END) AS women_per_100,
         100.0 * SUM(CASE WHEN w.gender = 'Men' THEN w.resignations END)
               / SUM(CASE WHEN w.gender = 'Men' THEN w.headcount END) AS men_per_100
  FROM workforce w
  JOIN employers e USING (employer_abn)
  GROUP BY e.industry
)
SELECT industry,
       ROUND(women_per_100, 1) AS women_per_100,
       ROUND(men_per_100, 1) AS men_per_100,
       ROUND(women_per_100 - men_per_100, 1) AS gap_points,
       RANK() OVER (ORDER BY women_per_100 - men_per_100 DESC) AS gap_rank
FROM rates
ORDER BY gap_rank;
