-- Best-worst score of every barrier within each childcare-use group, ranked inside the group.
with scores as (
    select r.usage,
           b.barrier,
           1.0 * (sum(b.is_biggest) - sum(b.is_smallest)) / count(*) as bw_score
    from bws b
    join respondent r using (case_id)
    group by r.usage, b.barrier
)
select usage,
       barrier,
       round(bw_score, 3) as bw_score,
       rank() over (partition by usage order by bw_score desc) as rank_in_group
from scores
order by usage, rank_in_group;
