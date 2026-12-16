-- How many of the six rules each dataset passes.
select open_licence + machine_readable + described + named_contact + schedule_stated + tagged as rules_passed,
       count(*) as datasets,
       round(100.0 * count(*) / sum(count(*)) over (), 1) as pct
from dataset_checks
group by rules_passed
order by rules_passed;
