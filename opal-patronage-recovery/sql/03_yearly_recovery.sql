-- The recovery year by year: trips in each 12 months to October, by mode and for the network, as a
-- percentage of the 12 months to October 2019, and the change on the year before. Starts with the
-- first full year (to October 2017).
with yearly as (
    select year(add_months(month, 2)) as year_to_october, mode, sum(trips) as trips
    from gold_monthly
    where month >= '2016-11-01'
    group by 1, 2
    union all
    select year(add_months(month, 2)), 'All modes', sum(trips)
    from gold_monthly
    where month >= '2016-11-01'
    group by 1
)
select year_to_october, mode, trips,
       round(100 * trips / max(if(year_to_october = 2019, trips, null)) over (partition by mode), 1)
           as pct_of_2019,
       round(100 * (trips / lag(trips) over (partition by mode order by year_to_october) - 1), 1)
           as change_on_year_pct
from yearly
order by mode, year_to_october;
