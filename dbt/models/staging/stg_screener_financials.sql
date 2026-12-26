-- Screener.in company data in long format (INR crore).
select
    statement,
    cast(period_end as date)  as period_end,
    line_item,
    cast(value as double)     as value
from {{ source('raw', 'screener_financials') }}
