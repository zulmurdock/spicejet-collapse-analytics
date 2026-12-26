-- DGCA Handbook: airline operating financial summary, Rs million.
select
    fiscal_year, airline, airline_group,
    cast(operating_revenue_mn as double)  as operating_revenue_mn,
    cast(operating_expenses_mn as double) as operating_expenses_mn,
    cast(operating_result_mn as double)   as operating_result_mn
from {{ source('raw', 'handbook_financials') }}
