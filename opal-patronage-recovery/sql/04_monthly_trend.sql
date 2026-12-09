-- Monthly trips by mode and for the whole network, each month as a percentage of the same calendar
-- month in the base year (modes with a full base year only), and a rolling 12-month total.
with monthly as (
    select month, mode, sum(trips) as trips from gold_monthly group by month, mode
    union all
    select month, 'All modes', sum(trips) from gold_monthly group by month
),
base as (
    select mode, month(month) as calendar_month, trips,
           count(*) over (partition by mode) as base_months
    from monthly
    where month between '2018-11-01' and '2019-10-01'
)
select m.month, m.mode, m.trips,
       if(b.base_months = 12, round(100 * m.trips / b.trips, 1), null) as pct_of_base,
       sum(m.trips) over (partition by m.mode order by m.month rows between 11 preceding and current row)
           as trips_12m
from monthly m
left join base b on b.mode = m.mode and b.calendar_month = month(m.month)
order by m.mode, m.month;
