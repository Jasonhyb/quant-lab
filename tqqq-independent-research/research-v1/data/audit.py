"""Offline source and corporate-action checks; no strategy calculations."""
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd
from lxml import html
from build_prices import HERE, chart, TICKERS, market_dates


def distribution_check(ticker, df, events):
    distributed = pd.Series(0., index=df.index)
    for kind in ["dividends", "capitalGains"]:
        for event in events.get(kind, {}).values():
            date = market_dates([event["date"]])[0]
            assert date in distributed.index
            distributed.loc[date] += event["amount"]
    actual = df.adjclose / df.adjclose.shift()
    cash_reinvested = (df.close + distributed) / df.close.shift()
    # Yahoo's usual backward adjustment uses D/previous close, not D/ex close.
    yahoo_formula = df.close / (df.close.shift() - distributed)
    out = pd.DataFrame({"ticker":ticker,"cash":distributed,"total_daily":actual-1,
                        "cash_daily":cash_reinvested-1, "previous_close_method":yahoo_formula-1})
    return out, {
        "dividend_count":len(events.get("dividends", {})), "split_count":len(events.get("splits", {})),
        "gain_count":len(events.get("capitalGains", {})), "first":str(df.index[0].date()),
        "last":str(df.index[-1].date()), "rows":len(df), "duplicates":int(df.index.duplicated().sum()),
        "any_price_or_volume_null":int(df.isna().any(axis=1).sum()),
        "cash_formula_max_daily_abs_bps":(actual-cash_reinvested).abs().max()*1e4,
        "vendor_formula_max_daily_abs_bps":(actual-yahoo_formula).abs().max()*1e4,
        "cash_formula_end_wealth_diff_pct":(cash_reinvested.prod()/actual.prod()-1)*100,
        "vendor_formula_end_wealth_diff_pct":(yahoo_formula.prod()/actual.prod()-1)*100,
    }


def reference_years():
    doc = html.parse(HERE / "raw/totalrealreturns.txt")
    rows = doc.xpath('//h3[normalize-space(.)="Annual Returns"]/following-sibling::table[1]/tbody/tr')
    ret = {}
    for row in rows:
        vals = [''.join(td.itertext()).strip() for td in row.xpath('./td')]
        if len(vals) != 4 or not re.fullmatch(r'20\d\d',vals[0]):
            continue
        year = int(vals[0])
        if 2011 <= year <= 2025:
            ret[year] = [float(x.replace('−','-').removesuffix('%'))/100 for x in vals[1:]]
    assert sorted(ret)==list(range(2011,2026))
    return pd.DataFrame.from_dict(ret, orient="index", columns=TICKERS).sort_index()


def main():
    totals = {}
    dayframes = []
    for ticker in TICKERS:
        df, events = chart(ticker)
        out, totals[ticker] = distribution_check(ticker,df,events)
        dayframes.append(out)
        # Close × volume is a daily liquidity proxy only, including non-auction trading.
        holdout = df.loc["2018-01-01":"2025-12-31"]
        dollar_volume = holdout.close * holdout.volume
        totals[ticker]["holdout_volume_zero_sessions"] = int((dollar_volume == 0).sum())
        totals[ticker]["holdout_close_x_volume_min_usd"] = dollar_volume.min()
        totals[ticker]["holdout_close_x_volume_median_usd"] = dollar_volume.median()
        ret = df.adjclose.pct_change()
        totals[ticker]["worst_day"] = str(ret.idxmin().date())
        totals[ticker]["worst_day_return"] = ret.min()
        totals[ticker]["best_day"] = str(ret.idxmax().date())
        totals[ticker]["best_day_return"] = ret.max()
    all_days = pd.concat(dayframes)
    all_days.to_csv(HERE/"action_audit.csv")
    px = pd.read_csv(HERE/"prices.csv",index_col=0,parse_dates=True)
    ref = reference_years()
    ann = px.groupby(px.index.year).last().pct_change().loc[ref.index]
    compare = pd.concat({"yahoo":ann, "published":ref, "difference_bps":(ann-ref)*1e4},axis=1)
    compare.index.name = 'year'
    compare.to_csv(HERE/"year_audit.csv")
    nav = pd.read_csv(HERE/"raw/proshares_nav.txt",parse_dates=["Date"],date_format='%m/%d/%Y').set_index("Date")
    c, _ = chart("TQQQ")
    nav = nav.loc[c.index[0]:c.index[-1]] if nav.index.is_monotonic_increasing else nav.sort_index().loc[c.index[0]:c.index[-1]]
    assert nav.index.is_unique
    common = nav.index.intersection(c.index)
    premium = c.loc[common,"close"]/nav.loc[common,"NAV"]-1
    summary = {
        "tickers":totals, "source_annual_max_abs_bps":((ann-ref).abs().max()*1e4).to_dict(),
        "nav_rows":len(nav), "close_rows":len(c), "nav_common_dates":len(common),
        "nav_only_dates":list(map(str,nav.index.difference(c.index).date)),
        "close_only_dates":list(map(str,c.index.difference(nav.index).date)),
        "premium_median_abs_bps":premium.abs().median()*1e4,
        "premium_99pct_abs_bps":premium.abs().quantile(.99)*1e4,
        "premium_max_abs_bps":premium.abs().max()*1e4,
        "premium_max_date":str(premium.abs().idxmax().date())}
    (HERE/"audit.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
