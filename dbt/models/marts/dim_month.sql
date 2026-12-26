-- One row per month in the data, with the Indian fiscal year (April to March).
with months as (
    select distinct month_start from {{ ref('stg_dgca_market_share') }}
)
select
    month_start,
    extract(year from month_start)  as calendar_year,
    extract(month from month_start) as month_number,
    case
        when extract(month from month_start) >= 4
            then cast(extract(year from month_start) as varchar) || '-' || substr(cast(extract(year from month_start) + 1 as varchar), 3, 2)
        else cast(extract(year from month_start) - 1 as varchar) || '-' || substr(cast(extract(year from month_start) as varchar), 3, 2)
    end as fiscal_year
from months
