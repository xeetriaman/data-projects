-- The governance rules, one column per rule: 1 = the dataset passes, 0 = it fails.
-- A dataset with a regular update schedule, made only of downloadable files, is overdue when its newest
-- file is older than twice its schedule at the snapshot date (the newest resource date in the catalogue).
-- Datasets with a service or link are left out (overdue is null): those update in place.
drop view if exists dataset_checks;
create view dataset_checks as
with latest as (
    select dataset_id,
           max(format_class = 'structured') as has_structured,
           max(updated) as last_updated,
           min(is_file) as files_only
    from resource
    group by dataset_id
),
snapshot as (select max(updated) as as_of from resource),
schedule(update_freq, period_days) as (
    values ('daily', 1), ('weekly', 7), ('fortnightly', 14), ('monthly', 31),
           ('quarterly', 92), ('biannually', 183), ('annually', 366)
)
select d.dataset_id, d.title, d.organisation, d.source, d.update_freq,
       d.is_open_licence                               as open_licence,
       coalesce(l.has_structured, 0)                   as machine_readable,
       d.description_chars >= 100                      as described,
       d.has_contact                                   as named_contact,
       d.update_freq not in ('', 'unknown')            as schedule_stated,
       d.num_tags > 0                                  as tagged,
       s.period_days,
       l.last_updated,
       case when s.period_days is null or l.files_only is not 1 then null
            else julianday(snapshot.as_of) - julianday(l.last_updated) > 2 * s.period_days
       end                                             as overdue
from dataset d
cross join snapshot
left join latest l on l.dataset_id = d.dataset_id
left join schedule s on s.update_freq = d.update_freq;
