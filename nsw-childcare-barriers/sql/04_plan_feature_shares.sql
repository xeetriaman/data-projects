-- For every level of every plan feature: how often a plan with it was picked as the most and least
-- preferred of the three on screen. With no preference, each would be about 33%.
with levels as (
    select 'subsidy' as feature, case when subsidy = 0 then 'No change' else '$' || subsidy || ' a day' end
           as level, is_most, is_least from dce
    union all select 'access', access, is_most, is_least from dce
    union all select 'flexibility', flexibility, is_most, is_least from dce
    union all select 'staff', staff, is_most, is_least from dce
    union all select 'facilities', facilities, is_most, is_least from dce
    union all select 'information', information, is_most, is_least from dce
    union all select 'service_type', service_type, is_most, is_least from dce
)
select feature,
       level,
       count(*) as times_shown,
       round(100.0 * avg(is_most), 1) as pct_most_preferred,
       round(100.0 * avg(is_least), 1) as pct_least_preferred
from levels
group by feature, level
order by feature, pct_most_preferred desc;
