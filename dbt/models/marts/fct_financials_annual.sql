-- Grain: one row per fiscal year. SpiceJet's income statement, balance sheet and ratios (INR crore).
-- Ratios are computed HERE (not in Power BI) so every dashboard uses the same definition.
with p as (
    select period_end,
        max(case when line_item = 'sales'              then value end) as sales,
        max(case when line_item = 'raw_material_cost'  then value end) as raw_material_cost,
        max(case when line_item = 'change_in_inventory' then value end) as change_in_inventory,
        max(case when line_item = 'power_and_fuel'     then value end) as power_and_fuel,
        max(case when line_item = 'other_mfr_exp'      then value end) as other_mfr_exp,
        max(case when line_item = 'employee_cost'      then value end) as employee_cost,
        max(case when line_item = 'selling_and_admin'  then value end) as selling_and_admin,
        max(case when line_item = 'other_expenses'     then value end) as other_expenses,
        max(case when line_item = 'other_income'       then value end) as other_income,
        max(case when line_item = 'depreciation'       then value end) as depreciation,
        max(case when line_item = 'interest'           then value end) as interest,
        max(case when line_item = 'profit_before_tax'  then value end) as profit_before_tax,
        max(case when line_item = 'net_profit'         then value end) as net_profit
    from {{ ref('stg_screener_financials') }}
    where statement = 'annual_pnl'
    group by period_end
),
b as (
    select period_end,
        max(case when line_item = 'borrowings'           then value end) as borrowings,
        max(case when line_item = 'equity_share_capital' then value end) as equity_share_capital,
        max(case when line_item = 'reserves'             then value end) as reserves,
        max(case when line_item = 'cash_bank'            then value end) as cash_bank,
        max(case when line_item = 'total'                then value end) as total_assets
    from {{ ref('stg_screener_financials') }}
    where statement = 'balance_sheet'
    group by period_end
),
c as (
    select period_end,
        max(case when line_item = 'cash_from_operating_activity' then value end) as cash_from_operations
    from {{ ref('stg_screener_financials') }}
    where statement = 'cash_flow'
    group by period_end
),
joined as (
    select p.*, b.borrowings, b.cash_bank, b.total_assets,
           b.equity_share_capital + b.reserves as net_worth,
           c.cash_from_operations,
           -- Screener's identity: operating profit = sales - total operating costs
           p.sales - (coalesce(p.raw_material_cost,0) - coalesce(p.change_in_inventory,0)
                      + coalesce(p.power_and_fuel,0) + coalesce(p.other_mfr_exp,0)
                      + coalesce(p.employee_cost,0) + coalesce(p.selling_and_admin,0)
                      + coalesce(p.other_expenses,0)) as operating_profit
    from p
    left join b on p.period_end = b.period_end
    left join c on p.period_end = c.period_end
)
select
    period_end,
    case when extract(month from period_end) >= 4
         then cast(extract(year from period_end) as varchar) || '-' || substr(cast(extract(year from period_end) + 1 as varchar), 3, 2)
         else cast(extract(year from period_end) - 1 as varchar) || '-' || substr(cast(extract(year from period_end) as varchar), 3, 2)
    end as fiscal_year,
    'FY' || substr(cast(extract(year from period_end) as varchar), 3, 2) as fy_label,
    sales, operating_profit, other_income, depreciation, interest,
    profit_before_tax, net_profit,
    employee_cost, power_and_fuel, other_expenses,
    borrowings, net_worth, cash_bank, total_assets, cash_from_operations,
    -- ratios
    round(100.0 * power_and_fuel  / nullif(sales, 0), 2)               as fuel_pct_of_sales,
    round(100.0 * employee_cost   / nullif(sales, 0), 2)               as employee_pct_of_sales,
    round(100.0 * operating_profit / nullif(sales, 0), 2)              as operating_margin_pct,
    round(100.0 * net_profit      / nullif(sales, 0), 2)               as net_margin_pct,
    round((profit_before_tax + interest) / nullif(interest, 0), 2)     as interest_coverage_x,
    -- debt-to-equity is meaningless when net worth is negative, so it is left empty then
    case when net_worth > 0 then round(borrowings / net_worth, 2) end  as debt_to_equity_x,
    case when net_worth <= 0 then true else false end                  as net_worth_negative,
    -- Screener regrouped costs in FY26 (other expenses jumps); compare cost lines across that break with care
    case when coalesce(other_mfr_exp, 0) = 0 and coalesce(selling_and_admin, 0) = 0
         then true else false end                                       as cost_lines_regrouped
from joined
