-- Grain: one row per month. SpiceJet's own domestic scheduled traffic (Excel) next to DGCA's view.
select
    t.month_start,
    t.departures,
    t.passengers,
    t.available_seat_km_thousand,
    t.pax_load_factor_pct        as load_factor_pct_excel,
    f.load_factor_pct            as load_factor_pct_dgca,
    f.pax_lakh * 100000          as passengers_dgca,
    f.cancellation_rate_pct,
    f.otp_pct,
    f.delay_over_2h_pct
from {{ ref('stg_spicejet_traffic') }} t
left join {{ ref('fct_airline_month') }} f
    on t.month_start = f.month_start and f.airline = 'SpiceJet'
where t.segment = 'scheduled_domestic'
