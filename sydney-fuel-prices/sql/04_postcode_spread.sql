-- Shopping around close to home: on each day, how far the cheapest U91 in a postcode sits below that
-- postcode's average. Postcodes with at least 4 stations reporting on 300 or more days.
with day_postcode as (
    select d.date, s.postcode,
           avg(d.price) - min(d.price) as saving,
           max(d.price) - min(d.price) as spread,
           count(*) as stations
    from fact_daily_price d
    join dim_station s on s.station_id = d.station_id
    where d.fuel = 'U91'
    group by d.date, s.postcode
    having count(*) >= 4
)
select postcode,
       (select suburb from dim_station s where s.postcode = p.postcode and s.is_sydney = 1
        group by suburb order by count(*) desc, suburb limit 1) as main_suburb,
       round(avg(stations), 1) as avg_stations,
       round(avg(saving), 1) as cheapest_vs_avg,
       round(avg(spread), 1) as cheapest_vs_dearest,
       count(*) as days
from day_postcode p
group by postcode
having count(*) >= 300
order by cheapest_vs_avg desc;
