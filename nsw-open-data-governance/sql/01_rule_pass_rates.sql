-- Share of datasets passing each governance rule: across the whole catalogue, and leaving out the
-- OpenGov archive (government publications harvested as one dataset per document).
with rules as (
    select source, 'Open licence' as rule, open_licence as pass from dataset_checks
    union all select source, 'Machine-readable format', machine_readable from dataset_checks
    union all select source, 'Description of 100+ characters', described from dataset_checks
    union all select source, 'Named contact', named_contact from dataset_checks
    union all select source, 'Update schedule stated', schedule_stated from dataset_checks
    union all select source, 'At least one keyword', tagged from dataset_checks
)
select rule,
       sum(pass) as datasets_passing,
       round(100.0 * avg(pass), 1) as pct_all,
       round(100.0 * avg(case when source <> 'OpenGov' then pass end), 1) as pct_excl_opengov
from rules
group by rule
order by pct_all;
