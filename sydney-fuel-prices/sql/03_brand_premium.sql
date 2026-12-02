-- How much more (or less) each brand charges than the Sydney average on the same day, for brands with
-- at least 15 Sydney stations selling that fuel. Ranked cheapest first within each fuel.
with priced as (
    select d.fuel, s.brand, d.station_id,
           d.price - avg(d.price) over (partition by d.fuel, d.date) as vs_day_avg
    from fact_daily_price d
    join dim_station s on s.station_id = d.station_id
    where d.fuel in ('E10', 'U91')
)
select fuel, brand,
       count(distinct station_id) as stations,
       round(avg(vs_day_avg), 1) as cents_vs_sydney_avg,
       rank() over (partition by fuel order by avg(vs_day_avg)) as cheapest_rank
from priced
group by fuel, brand
having count(distinct station_id) >= 15
order by fuel, cheapest_rank;
