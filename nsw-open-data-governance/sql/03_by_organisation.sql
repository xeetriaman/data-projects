-- Agency scorecard: organisations publishing at least 25 datasets, ranked by the average number of
-- rules their datasets pass (out of six).
select organisation,
       count(*) as datasets,
       round(avg(open_licence + machine_readable + described + named_contact + schedule_stated + tagged), 2)
           as avg_rules_passed,
       round(100.0 * avg(open_licence), 1) as open_licence,
       round(100.0 * avg(machine_readable), 1) as machine_readable,
       round(100.0 * avg(described), 1) as described,
       round(100.0 * avg(named_contact), 1) as named_contact,
       round(100.0 * avg(schedule_stated), 1) as schedule_stated,
       round(100.0 * avg(tagged), 1) as tagged,
       round(100.0 * avg(open_licence + machine_readable + described + named_contact
                         + schedule_stated + tagged = 6), 1) as pct_all_six,
       rank() over (order by avg(open_licence + machine_readable + described + named_contact
                                 + schedule_stated + tagged) desc) as score_rank
from dataset_checks
group by organisation
having count(*) >= 25
order by score_rank;
