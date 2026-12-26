-- One row per airline per month: passenger load factor (%).
select
    cast(month_start as date)         as month_start,
    airline,
    airline_group,
    cast(load_factor_pct as double)   as load_factor_pct
from {{ source('raw', 'dgca_load_factor') }}
