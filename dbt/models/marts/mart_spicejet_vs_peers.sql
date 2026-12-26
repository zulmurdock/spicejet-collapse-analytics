-- Grain: one row per month. The main table for the dashboard: SpiceJet next to IndiGo, the Air India
-- Group and the industry, with month-on-month and year-on-year changes and 3-month averages.
with sj as (
    select * from {{ ref('fct_airline_month') }} where airline = 'SpiceJet'
),
indigo as (
    select month_start, market_share_pct as indigo_share_pct
    from {{ ref('fct_airline_month') }} where airline = 'IndiGo'
),
ai as (
    select month_start, market_share_pct as air_india_group_share_pct
    from {{ ref('fct_group_month') }} where airline_group = 'Air India Group'
),
base as (
    select
        sj.month_start,
        dm.fiscal_year,
        sj.pax_lakh                    as spicejet_pax_lakh,
        sj.market_share_pct            as spicejet_share_pct,
        sj.load_factor_pct             as spicejet_load_factor_pct,
        sj.otp_pct                     as spicejet_otp_pct,
        sj.otp_airports                as otp_airports,
        sj.cancellation_rate_pct       as spicejet_cancellation_pct,
        sj.delay_over_2h_pct           as spicejet_delay_over_2h_pct,
        ind.otp_pct_weighted           as industry_otp_pct,
        ind.cancellation_rate_pct      as industry_cancellation_pct,
        ind.total_pax_lakh             as industry_pax_lakh,
        indigo.indigo_share_pct,
        ai.air_india_group_share_pct
    from sj
    left join {{ ref('dim_month') }} dm on sj.month_start = dm.month_start
    left join {{ ref('fct_industry_month') }} ind on sj.month_start = ind.month_start
    left join indigo on sj.month_start = indigo.month_start
    left join ai on sj.month_start = ai.month_start
)
select
    base.*,
    spicejet_otp_pct - industry_otp_pct                       as otp_gap_vs_industry_pts,
    spicejet_cancellation_pct - industry_cancellation_pct     as cancellation_gap_vs_industry_pts,
    spicejet_pax_lakh - lag(spicejet_pax_lakh, 1)  over (order by month_start) as pax_change_mom_lakh,
    round(100.0 * (spicejet_pax_lakh / nullif(lag(spicejet_pax_lakh, 12) over (order by month_start), 0) - 1), 1) as pax_change_yoy_pct,
    spicejet_share_pct - lag(spicejet_share_pct, 1) over (order by month_start) as share_change_mom_pts,
    round(avg(spicejet_share_pct)        over (order by month_start rows between 2 preceding and current row), 2) as share_3m_avg,
    round(avg(spicejet_otp_pct)          over (order by month_start rows between 2 preceding and current row), 1) as otp_3m_avg,
    round(avg(spicejet_cancellation_pct) over (order by month_start rows between 2 preceding and current row), 2) as cancellation_3m_avg
from base
