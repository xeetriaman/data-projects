-- fact_daily_price must hold one row per date, station and fuel, on known dates and Sydney stations.
select d.date, d.station_id, d.fuel
from fact_daily_price d
left join dim_date dd on dd.date = d.date
left join dim_station s on s.station_id = d.station_id
group by d.date, d.station_id, d.fuel
having count(*) > 1 or max(dd.date) is null or max(s.is_sydney) <> 1;
