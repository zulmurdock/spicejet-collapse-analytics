-- Fails (returns rows) for any month where airline shares do not add up to about 100%.
select month_start, sum(market_share_pct) as total_share
from {{ ref('fct_airline_month') }}
group by month_start
having abs(sum(market_share_pct) - 100) > 1.5
