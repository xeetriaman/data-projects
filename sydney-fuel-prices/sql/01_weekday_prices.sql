-- Is any day of the week cheaper? Sydney average price each day, compared with the average for its
-- Monday-to-Sunday week, so rising or falling months do not favour any weekday. Complete weeks only.
with daily as (
    select d.fuel, d.date, dd.weekday, dd.weekday_name, avg(d.price) as price,
           date(d.date, '-' || dd.weekday || ' days') as week_start
    from fact_daily_price d
    join dim_date dd on dd.date = d.date
    where d.fuel in ('E10', 'U91')
    group by d.fuel, d.date
),
weekly as (
    select *,
           price - avg(price) over (partition by fuel, week_start) as vs_week,
           count(*) over (partition by fuel, week_start) as days_in_week
    from daily
)
select fuel, weekday, weekday_name,
       round(avg(vs_week), 2) as cents_vs_week_avg,
       round(avg(price), 1) as avg_price,
       count(*) as weeks
from weekly
where days_in_week = 7
group by fuel, weekday
order by fuel, weekday;
