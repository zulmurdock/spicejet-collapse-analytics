-- One row per airline, from the seed map (the single source of truth for names).
select distinct
    airline,
    airline_group,
    case when airline = 'Industry' then true else false end as is_industry_total
from {{ ref('airline_map') }}
