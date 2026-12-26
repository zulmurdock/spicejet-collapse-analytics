-- Fails if operating profit + other income - depreciation - interest differs from reported
-- profit before tax by more than INR 1 crore. Checks our cost-line arithmetic.
select fiscal_year, operating_profit, other_income, depreciation, interest, profit_before_tax
from {{ ref('fct_financials_annual') }}
where abs(operating_profit + other_income - depreciation - interest - profit_before_tax) > 1
