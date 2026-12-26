-- Long format: one row per airline, month and metric (otp_pct, cancellation_rate_pct, ...).
select
    cast(month_start as date)   as month_start,
    airline,
    airline_group,
    metric,
    cast(value as double)       as value,
    cast(otp_airports as integer) as otp_airports
from {{ source('raw', 'dgca_ops') }}
