-- Datasets that promise a regular update and are made only of downloadable files: how many are overdue
-- (newest file older than twice the promised schedule), by schedule.
select update_freq as promised_update,
       min(period_days) as period_days,
       count(*) as datasets_checked,
       sum(overdue) as overdue,
       round(100.0 * avg(overdue), 1) as pct_overdue
from dataset_checks
where overdue is not null
group by update_freq
order by period_days;
