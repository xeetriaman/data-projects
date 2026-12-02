-- Every day in dim_date must have Sydney prices for E10 and U91.
select dd.date, f.fuel
from dim_date dd
cross join (select 'E10' as fuel union all select 'U91') f
left join fact_daily_price d on d.date = dd.date and d.fuel = f.fuel
group by dd.date, f.fuel
having count(d.price) = 0;
