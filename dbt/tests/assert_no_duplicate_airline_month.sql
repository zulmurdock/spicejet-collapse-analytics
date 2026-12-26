-- Fails if the same airline appears twice in the same month.
select month_start, airline, count(*) as n
from {{ ref('fct_airline_month') }}
group by month_start, airline
having count(*) > 1
