-- How far has each mode recovered? Trips in the latest 12 months (Nov 2025 to Oct 2026) against the
-- same 12 months before COVID (Nov 2018 to Oct 2019). Metro opened in May 2019, so its base year is
-- only six months, and light rail has opened new lines since (CBD and South East, Parramatta).
with periods as (
    select mode, trips,
           case when month between '2018-11-01' and '2019-10-01' then 'base'
                when month between '2025-11-01' and '2026-10-01' then 'latest' end as period
    from gold_monthly
)
select coalesce(mode, 'All modes') as mode,
       sum(if(period = 'base', trips, 0)) as trips_base,
       sum(if(period = 'latest', trips, 0)) as trips_latest,
       sum(if(period = 'latest', trips, 0)) - sum(if(period = 'base', trips, 0)) as change_trips,
       round(100 * sum(if(period = 'latest', trips, 0)) / sum(if(period = 'base', trips, 0)), 1)
           as recovery_pct
from periods
where period is not null
group by rollup(mode)
order by mode = 'All modes', trips_latest desc;
