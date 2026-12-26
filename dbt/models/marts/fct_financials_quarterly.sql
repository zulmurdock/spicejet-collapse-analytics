-- Grain: one row per quarter. SpiceJet quarterly P&L (INR crore).
select
    period_end,
    max(case when line_item = 'sales'             then value end) as sales,
    max(case when line_item = 'expenses'          then value end) as expenses,
    max(case when line_item = 'operating_profit'  then value end) as operating_profit,
    max(case when line_item = 'other_income'      then value end) as other_income,
    max(case when line_item = 'depreciation'      then value end) as depreciation,
    max(case when line_item = 'interest'          then value end) as interest,
    max(case when line_item = 'profit_before_tax' then value end) as profit_before_tax,
    max(case when line_item = 'net_profit'        then value end) as net_profit
from {{ ref('stg_screener_financials') }}
where statement = 'quarterly_pnl'
group by period_end
