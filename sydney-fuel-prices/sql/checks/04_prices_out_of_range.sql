-- Prices outside 50 to 400 cents per litre, in either fact table.
select price from fact_price_change where price not between 50 and 400
union all
select price from fact_daily_price where price not between 50 and 400;
