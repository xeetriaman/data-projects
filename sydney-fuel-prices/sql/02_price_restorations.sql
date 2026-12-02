-- The Sydney price cycle: days when the average U91 price jumped by 5 cents or more on the day before
-- (a "restoration"), with the days since the previous jump and the price it started from.
with daily as (
    select date, avg(price) as price
    from fact_daily_price
    where fuel = 'U91'
    group by date
),
moves as (
    select date, price, price - lag(price) over (order by date) as change
    from daily
),
jumps as (
    select date, round(price - change, 1) as price_before, round(price, 1) as price_after,
           round(change, 1) as jump
    from moves
    where change >= 5
)
select *, cast(julianday(date) - julianday(lag(date) over (order by date)) as int) as days_since_last
from jumps
order by date;
