-- Datasets that fail exactly one rule: the cheapest fixes. For each rule, how many datasets one change
-- would bring to full compliance, and which organisation holds the most of them.
with one_fail as (
    select organisation,
           case 0 when open_licence then 'Open licence'
                  when machine_readable then 'Machine-readable format'
                  when described then 'Description of 100+ characters'
                  when named_contact then 'Named contact'
                  when schedule_stated then 'Update schedule stated'
                  else 'At least one keyword' end as rule
    from dataset_checks
    where open_licence + machine_readable + described + named_contact + schedule_stated + tagged = 5
),
by_org as (
    select rule, organisation, count(*) as n,
           row_number() over (partition by rule order by count(*) desc, organisation) as pos
    from one_fail
    group by rule, organisation
)
select rule,
       sum(n) as datasets_one_fix_away,
       max(case when pos = 1 then organisation end) as top_organisation,
       max(case when pos = 1 then n end) as top_organisation_datasets
from by_org
group by rule
order by datasets_one_fix_away desc;
