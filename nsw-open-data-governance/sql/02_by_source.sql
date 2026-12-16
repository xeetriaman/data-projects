-- Rule pass rates by the portal each dataset was harvested from, with the share passing all six rules.
select source,
       count(*) as datasets,
       round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_of_catalogue,
       round(100.0 * avg(open_licence), 1) as open_licence,
       round(100.0 * avg(machine_readable), 1) as machine_readable,
       round(100.0 * avg(described), 1) as described,
       round(100.0 * avg(named_contact), 1) as named_contact,
       round(100.0 * avg(schedule_stated), 1) as schedule_stated,
       round(100.0 * avg(tagged), 1) as tagged,
       round(100.0 * avg(open_licence + machine_readable + described + named_contact
                         + schedule_stated + tagged = 6), 1) as pct_all_six
from dataset_checks
group by source
order by datasets desc;
