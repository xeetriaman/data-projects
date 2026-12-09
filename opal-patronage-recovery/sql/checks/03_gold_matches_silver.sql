-- gold_monthly must keep every trip in silver: totals per month and mode must match exactly.
with s as (select month, mode, sum(trips) as trips from silver group by month, mode),
     g as (select month, mode, sum(trips) as trips from gold_monthly group by month, mode)
select coalesce(s.month, g.month) as month, coalesce(s.mode, g.mode) as mode, s.trips, g.trips
from s
full join g on g.month = s.month and g.mode = s.mode
where s.trips is null or g.trips is null or s.trips <> g.trips;
