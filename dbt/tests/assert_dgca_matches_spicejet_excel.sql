-- Fails if DGCA's PDF passengers and SpiceJet's own Excel passengers differ by more than 5,000
-- in any month (DGCA rounds to 0.01 lakh = 1,000 passengers).
select month_start, passengers, passengers_dgca
from {{ ref('fct_spicejet_operations_month') }}
where passengers_dgca is not null
  and abs(passengers - passengers_dgca) > 5000
