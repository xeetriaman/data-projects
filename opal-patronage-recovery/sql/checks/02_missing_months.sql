-- Every mode must report every month between its first and last month.
with span as (
    select mode, explode(sequence(min(month), max(month), interval 1 month)) as month
    from silver
    group by mode
)
select span.mode, span.month
from span
left anti join (select distinct mode, month from silver) seen
    on seen.mode = span.mode and seen.month = span.month;
