-- DGCA Handbook: passengers and load factor by airline and fiscal year.
-- The same year appears in several handbooks (later ones revise earlier ones); keep the latest.
with ranked as (
    select
        fiscal_year, airline, airline_group,
        cast(passengers as double)          as passengers,
        cast(pax_load_factor_pct as double) as pax_load_factor_pct,
        is_provisional, handbook,
        row_number() over (partition by fiscal_year, airline order by handbook desc) as rn
    from {{ source('raw', 'handbook_airline_year') }}
)
select fiscal_year, airline, airline_group, passengers, pax_load_factor_pct, is_provisional, handbook
from ranked
where rn = 1
