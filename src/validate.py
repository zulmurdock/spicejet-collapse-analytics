"""Data quality checks. Each check returns (name, passed, detail). The pipeline prints all of them
and fails loudly if any check fails. Add a new check whenever you find a new way the data can be wrong.
Most of these also exist as dbt tests later; doing them in Python first teaches you what to test."""
import pandas as pd

from src.config import expected_months
from src.utils import month_start


def check(name, passed, detail=""):
    return dict(check=name, passed=bool(passed), detail=detail)


def run_all(t):
    """t is a dict of cleaned DataFrames (see pipeline.py)."""
    ms, lf, ops, sj = t["dgca_market_share"], t["dgca_load_factor"], t["dgca_ops"], t["spicejet_traffic"]
    results = []

    # 1. Coverage: every expected month is present
    expected = {month_start(y, m) for y, m in expected_months()}
    for name, df in (("market share", ms), ("load factor", lf)):
        missing = sorted(expected - set(df.month_start))
        results.append(check(f"{name}: all {len(expected)} months present", not missing, f"missing: {missing}"))
    ops_months = set(ops.month_start)
    results.append(check("ops: all months present", not (expected - ops_months), f"missing: {sorted(expected - ops_months)}"))

    # 2. No duplicate (month, airline)
    for name, df in (("market share", ms), ("load factor", lf)):
        dup = df.duplicated(["month_start", "airline"]).sum()
        results.append(check(f"{name}: no duplicate month+airline", dup == 0, f"{dup} duplicates"))

    # 3. Shares add up to about 100 for every month
    sums = ms.groupby("month_start").market_share_pct.sum()
    bad = sums[(sums < 98.5) | (sums > 101.5)]
    results.append(check("market share: monthly total between 98.5 and 101.5", bad.empty,
                         f"min {sums.min():.1f}, max {sums.max():.1f}; bad months: {list(bad.index)}"))

    # 4. Column-order guard: printed share must match pax / total pax. If we mapped columns to the
    #    wrong airlines, this fails.
    tot = ms.groupby("month_start").pax_lakh.transform("sum")
    diff = (ms.pax_lakh / tot * 100 - ms.market_share_pct).abs()
    worst = diff.max()
    results.append(check("market share: printed share matches pax/total (max gap 0.3 points)", worst <= 0.3,
                         f"worst gap {worst:.2f}"))

    # 5. SpiceJet cross-check against SpiceJet's own filing (Excel). 1 lakh = 100,000 passengers.
    s_dgca = ms[ms.airline == "SpiceJet"].set_index("month_start").pax_lakh * 100000
    s_xlsx = sj[sj.segment == "scheduled_domestic"].set_index("month_start").passengers
    j = pd.concat([s_dgca.rename("dgca"), s_xlsx.rename("xlsx")], axis=1).dropna()
    gap = (j.dgca - j.xlsx).abs().max()
    results.append(check("SpiceJet passengers: DGCA report vs SpiceJet Excel (max gap 3,000)", gap <= 3000,
                         f"{len(j)} months compared, worst gap {gap:,.0f}"))
    l_dgca = lf[lf.airline == "SpiceJet"].set_index("month_start").load_factor_pct
    l_xlsx = sj[sj.segment == "scheduled_domestic"].set_index("month_start").pax_load_factor_pct
    j = pd.concat([l_dgca.rename("dgca"), l_xlsx.rename("xlsx")], axis=1).dropna()
    gap = (j.dgca - j.xlsx).abs().max()
    results.append(check("SpiceJet load factor: DGCA report vs Excel (max gap 0.15 points)", gap <= 0.15, f"worst gap {gap:.2f}"))

    # 6. SpiceJet has ops figures in every month
    for metric in ("cancellation_rate_pct", "otp_pct"):
        got = set(ops[(ops.airline == "SpiceJet") & (ops.metric == metric)].month_start)
        results.append(check(f"ops: SpiceJet {metric} in every month", not (expected - got), f"missing: {sorted(expected - got)}"))

    # 7. Handbook fiscal-year passengers vs sum of the 12 DGCA monthly figures (Apr to Mar)
    hb = t["handbook_airline_year"]
    sj_hb = hb[hb.airline == "SpiceJet"].set_index("fiscal_year").passengers
    sj_m = ms[ms.airline == "SpiceJet"].copy()
    sj_m["fy"] = [f"{y if m >= 4 else y - 1}-{str((y if m >= 4 else y - 1) + 1)[-2:]}" for y, m in zip(sj_m.year, sj_m.month)]
    for fy, grp in sj_m.groupby("fy"):
        if len(grp) == 12 and fy in sj_hb.index:
            monthly = grp.pax_lakh.sum() * 100000
            rel = abs(monthly - sj_hb[fy]) / sj_hb[fy]
            results.append(check(f"SpiceJet FY{fy} passengers: handbook vs sum of months (within 1%)", rel <= 0.01,
                                 f"handbook {sj_hb[fy]:,.0f} vs months {monthly:,.0f} ({rel:.2%})"))

    # 8. Screener: balance sheet balances, and the four quarters add up to the year
    sc = t["screener_financials"]
    bs = sc[sc.statement == "balance_sheet"].pivot_table(index="period_end", columns="line_item", values="value", aggfunc="first")
    liab = bs.equity_share_capital + bs.reserves + bs.borrowings + bs.other_liabilities
    assets = bs.net_block + bs.capital_work_in_progress.fillna(0) + bs.investments + bs.other_assets
    results.append(check("Screener: liabilities = assets every year (gap under 1)", ((liab - assets).abs() < 1).all(),
                         f"worst gap {(liab - assets).abs().max():.2f}"))
    q = sc[(sc.statement == "quarterly_pnl") & (sc.line_item == "net_profit") & sc.period_end.between("2025-04-01", "2026-03-31")]
    a = sc[(sc.statement == "annual_pnl") & (sc.line_item == "net_profit") & (sc.period_end == "2026-03-31")]
    if len(q) == 4 and len(a) == 1:
        gap = abs(q.value.sum() - a.value.iloc[0])
        results.append(check("Screener: FY26 net profit = sum of 4 quarters (gap under 1)", gap < 1, f"gap {gap:.2f}"))
    return pd.DataFrame(results)
