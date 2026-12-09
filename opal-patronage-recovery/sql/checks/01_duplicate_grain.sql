-- silver must hold one row per month, mode, line and card type.
select month, mode, line, card_type
from silver
group by month, mode, line, card_type
having count(*) > 1;
