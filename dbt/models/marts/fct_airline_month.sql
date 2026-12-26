-- Grain: one row per airline per month. Market share + load factor + operations side by side.
with ops as (
    select
        month_start, airline,
        max(case when metric = 'otp_pct'                then value end) as otp_pct,
        -- DGCA measured OTP at 4 airports in 2024, 6 in 2025 and 10 in 2026: do not compare levels naively
        max(case when metric = 'otp_pct'                then otp_airports end) as otp_airports,
        max(case when metric = 'cancellation_rate_pct'  then value end) as cancellation_rate_pct,
        max(case when metric = 'delay_over_2h_pct'      then value end) as delay_over_2h_pct,
        max(case when metric = 'complaints_per_10k_pax' then value end) as complaints_per_10k_pax
    from {{ ref('stg_dgca_ops') }}
    group by month_start, airline
)
select
    ms.month_start,
    ms.airline,
    ms.airline_group,
    ms.pax_lakh,
    ms.market_share_pct,
    lf.load_factor_pct,
    ops.otp_pct,
    ops.otp_airports,
    ops.cancellation_rate_pct,
    ops.delay_over_2h_pct,
    ops.complaints_per_10k_pax
from {{ ref('stg_dgca_market_share') }} ms
left join {{ ref('stg_dgca_load_factor') }} lf
    on ms.month_start = lf.month_start and ms.airline = lf.airline
left join ops
    on ms.month_start = ops.month_start and ms.airline = ops.airline
