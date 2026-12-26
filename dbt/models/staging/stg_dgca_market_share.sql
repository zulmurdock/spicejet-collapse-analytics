-- One row per airline per month: passengers (lakh) and market share (%).
select
    cast(month_start as date)        as month_start,
    airline,
    airline_group,
    cast(pax_lakh as double)         as pax_lakh,
    cast(market_share_pct as double) as market_share_pct
from {{ source('raw', 'dgca_market_share') }}
