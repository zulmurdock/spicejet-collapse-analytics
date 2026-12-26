-- Grain: one row per airline GROUP per month (so Air India + Vistara + AIX Connect compare fairly
-- across the 2024 mergers). Rows never overlap within a month, so summing is safe.
select
    month_start,
    airline_group,
    sum(pax_lakh)          as pax_lakh,
    sum(market_share_pct)  as market_share_pct,
    -- passenger-weighted average load factor
    sum(load_factor_pct * pax_lakh) / nullif(sum(case when load_factor_pct is not null then pax_lakh end), 0) as load_factor_pct
from {{ ref('fct_airline_month') }}
group by month_start, airline_group
