-- SpiceJet's own monthly traffic statistics (DGCA Excel files), by segment.
select
    cast(month_start as date)                as month_start,
    segment,
    cast(departures as double)               as departures,
    cast(passengers as double)               as passengers,
    cast(passenger_km_thousand as double)    as passenger_km_thousand,
    cast(available_seat_km_thousand as double) as available_seat_km_thousand,
    cast(pax_load_factor_pct as double)      as pax_load_factor_pct
from {{ source('raw', 'spicejet_traffic') }}
