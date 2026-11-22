-- Promotions into management per 100 non-managers, by employment status and gender.
-- WGEA records each promotion under the status of the new manager role, so part-time staff
-- promoted into full-time roles are counted in the full-time row.
SELECT w.employment_status,
       w.gender,
       SUM(w.headcount) AS non_managers,
       SUM(w.promoted_to_manager) AS promoted,
       ROUND(100.0 * SUM(w.promoted_to_manager) / SUM(w.headcount), 2) AS per_100,
       ROUND(100.0 * SUM(w.headcount) / SUM(SUM(w.headcount)) OVER (PARTITION BY w.gender), 1) AS pct_of_gender
FROM workforce w
WHERE w.level = 'Non-manager'
GROUP BY w.employment_status, w.gender
ORDER BY w.employment_status, w.gender DESC;
