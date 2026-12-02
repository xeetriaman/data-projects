-- The same station, fuel and time loaded more than once.
select station_id, fuel, changed_at
from fact_price_change
group by station_id, fuel, changed_at
having count(*) > 1;
