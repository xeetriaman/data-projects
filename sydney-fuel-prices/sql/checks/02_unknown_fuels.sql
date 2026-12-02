-- Price changes whose fuel code is missing from dim_fuel.
select f.fuel
from fact_price_change f
left join dim_fuel d on d.fuel = f.fuel
where d.fuel is null;
