-- Price changes whose station is missing from dim_station.
select f.station_id
from fact_price_change f
left join dim_station s on s.station_id = f.station_id
where s.station_id is null;
