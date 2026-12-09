-- Who has come back? Recovery by card group across the whole network, latest 12 months against the
-- same months before COVID, and each group's share of all trips then and now. Adult includes
-- contactless bank card taps, which replaced many adult Opal cards after 2019.
with totals as (
    select card_group,
           sum(if(month between '2018-11-01' and '2019-10-01', trips, 0)) as trips_base,
           sum(if(month between '2025-11-01' and '2026-10-01', trips, 0)) as trips_latest
    from gold_monthly
    group by card_group
)
select card_group, trips_base, trips_latest,
       round(100 * trips_latest / trips_base, 1) as recovery_pct,
       round(100 * trips_base / sum(trips_base) over (), 1) as share_base_pct,
       round(100 * trips_latest / sum(trips_latest) over (), 1) as share_latest_pct
from totals
order by trips_base desc;
