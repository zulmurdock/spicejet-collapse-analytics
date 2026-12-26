-- Grain: one row per month. Whole-industry totals and DGCA's industry-wide ops numbers.
-- DGCA does NOT publish an industry-wide on-time performance figure, only per-airline OTP.
-- otp_pct_weighted is OUR proxy: the passenger-weighted average of the airlines that report OTP
-- that month. Say "weighted average of reporting airlines" when you quote it.
with pax as (
    select month_start, sum(pax_lakh) as total_pax_lakh
    from {{ ref('stg_dgca_market_share') }}
    group by month_start
),
ops as (
    select
        month_start,
        max(case when metric = 'cancellation_rate_pct' then value end) as cancellation_rate_pct,
        max(case when metric = 'delay_over_2h_pct'     then value end) as delay_over_2h_pct,
        max(case when metric = 'complaints_per_10k_pax' then value end) as complaints_per_10k_pax
    from {{ ref('stg_dgca_ops') }}
    where airline = 'Industry'
    group by month_start
),
otp as (
    select month_start,
           sum(otp_pct * pax_lakh) / nullif(sum(pax_lakh), 0) as otp_pct_weighted
    from {{ ref('fct_airline_month') }}
    where otp_pct is not null
    group by month_start
)
select pax.month_start, pax.total_pax_lakh,
       otp.otp_pct_weighted,
       ops.cancellation_rate_pct, ops.delay_over_2h_pct, ops.complaints_per_10k_pax
from pax
left join ops on pax.month_start = ops.month_start
left join otp on pax.month_start = otp.month_start
