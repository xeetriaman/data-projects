-- Best-worst score of each barrier category for Sydney and the rest of NSW, and the gap between them.
with scores as (
    select b.category,
           1.0 * (sum(case when r.region = 'Sydney' then b.is_biggest - b.is_smallest end))
               / sum(r.region = 'Sydney') as sydney,
           1.0 * (sum(case when r.region = 'Rest of NSW' then b.is_biggest - b.is_smallest end))
               / sum(r.region = 'Rest of NSW') as rest_of_nsw
    from bws b
    join respondent r using (case_id)
    group by b.category
)
select category,
       round(sydney, 3) as sydney,
       round(rest_of_nsw, 3) as rest_of_nsw,
       round(sydney - rest_of_nsw, 3) as sydney_minus_rest
from scores
order by sydney desc;
