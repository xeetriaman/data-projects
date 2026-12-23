-- Best-worst score for each of the 28 barriers: (times picked biggest - times picked smallest) / times shown.
-- It runs from -1 (always the smallest barrier on screen) to +1 (always the biggest).
select category,
       barrier,
       count(*) as times_shown,
       sum(is_biggest) as times_biggest,
       sum(is_smallest) as times_smallest,
       round(1.0 * (sum(is_biggest) - sum(is_smallest)) / count(*), 3) as bw_score,
       rank() over (order by 1.0 * (sum(is_biggest) - sum(is_smallest)) / count(*) desc) as rank
from bws
group by category, barrier
order by rank;
