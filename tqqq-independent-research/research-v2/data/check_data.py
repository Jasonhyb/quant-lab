"""Cross-source, calendar, action, and version diagnostics, kept apart from strategy scoring."""
from hashlib import sha256
from pathlib import Path
from datetime import datetime, timezone
import json
import sys
import re
import pandas as pd
from lxml import html
from build_prices import DATA, TICKERS, chart, market_dates
from fetch_charts import jobs


def annual_reference(symbol):
    htmlfile=DATA/"raw"/("annual_"+symbol+".html")
    rows=html.parse(htmlfile).xpath('//h3[normalize-space(.)="Annual Returns"]/following-sibling::table[1]/tbody/tr')
    values={}
    for row in rows:
        fields=[td.text_content().strip() for td in row.xpath("./td")]
        if len(fields)!=2 or not re.fullmatch(r"20\d\d", fields[0]):
            continue
        year=int(fields[0])
        if 2011<=year<=2025:
            values[year]=float(fields[1].replace("−","-").removesuffix("%"))/100
    assert sorted(values)==list(range(2011,2026))
    return pd.Series(values).sort_index()


def main(v1_prices):
    px=pd.read_csv(DATA/"prices.csv",index_col="Date",parse_dates=True)
    old=pd.read_csv(v1_prices,index_col="Date",parse_dates=True)
    assert old.index.equals(px.loc[:"2025-12-31"].index)
    overlap=[]
    for s in old.columns:
        oldval=old[s].dropna()
        current=px.loc[oldval.index,s]
        overlap.append(dict(symbol=s,sessions=len(current),max_abs_return_diff_bp=
                            (oldval.pct_change()-current.pct_change()).abs().max()*1e4,
                            max_abs_normalized_wealth_diff_bp=
                            ((current/current.iloc[0])/(oldval/oldval.iloc[0])-1).abs().max()*1e4))
    pd.DataFrame(overlap).to_csv(DATA/"v1_overlap.csv",index=False)
    action_summary=[]
    years=[]
    for symbol in TICKERS:
        d,actions=chart(symbol)
        div=pd.Series(0.,index=d.index)
        for group in ["dividends","capitalGains"]:
            for event in actions.get(group,{}).values():
                div.loc[market_dates([event["date"]])[0]]+=event["amount"]
        gross=d.adjclose/d.adjclose.shift()
        vendor=d.close/(d.close.shift()-div)
        # All sessions, including reserved period, for quality checks only (no return reporting).
        errors=(vendor-gross).abs()
        assert (d.volume>0).all()
        assert (d.high>=d[["open","close","low"]].max(axis=1)-0.001).all()
        assert (d.low<=d[["open","close","high"]].min(axis=1)+0.001).all()
        action_summary.append(dict(symbol=symbol,first=d.index[0].date(),last=d.index[-1].date(),
                        rows=len(d),missing_observations=d.isna().sum().sum(),
                        unexpected_session_count=len(d.index.symmetric_difference(px.index[px.index>=d.index[0]])),
                        split_events=len(actions.get("splits",{})),dividends=len(actions.get("dividends",{})),
                        capital_gains=len(actions.get("capitalGains",{})),max_abs_factor_error_bp=errors.max()*1e4,
                        largest_error_date=errors.idxmax().date()))
        annual=d.loc[:"2025-12-31","adjclose"].groupby(lambda x:x.year).last().pct_change().loc[2011:2025]
        reference=annual_reference(symbol)
        years.extend(dict(symbol=symbol,year=y,chart=annual.loc[y],reference=v,
                          diff_bp=(annual.loc[y]-v)*1e4) for y,v in reference.items())
    pd.DataFrame(action_summary).to_csv(DATA/"action_checks.csv",index=False)
    pd.DataFrame(years).to_csv(DATA/"annual_checks.csv",index=False)
    nav=[]
    for s in ["QLD","TQQQ"]:
        df=pd.read_csv(DATA/"raw"/(s+"_nav.csv"),parse_dates=["Date"],date_format="%m/%d/%Y").set_index("Date").sort_index()
        d,_=chart(s)
        df=df.loc[d.index[0]:d.index[-1]]
        assert df.index.is_unique
        deviation=(d.close/df.NAV-1).abs()*1e4
        nav.append(dict(symbol=s,provider_market_dates=len(d),nav_dates=len(df),
                        unmatched_days=len(df.index.symmetric_difference(d.index)),
                        abs_premium_bp_median=deviation.median(),abs_premium_bp_p99=deviation.quantile(.99)))
    pd.DataFrame(nav).to_csv(DATA/"nav_checks.csv",index=False)
    lookup=[]
    for url,p in jobs(DATA/"raw"):
        lookup.append(dict(name=p.name,url=url,status=200,bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest()))
    lookup.append(dict(name="",url="https://query2.finance.yahoo.com/v8/finance/chart/TQQQ",status="sandbox-proxy-000",note="initial sandbox request had no connection; then permitted public access"))
    for s in ["QLD","HYG","LQD","QQQ"]:
        name=f"nasdaq_{s}.json"
        url=f"https://api.nasdaq.com/api/quote/{s}/dividends?assetclass=etf&fromdate=2009-01-01&todate=2026-11-30&limit=600"
        lookup.append(dict(name=name,url=url,status=200,note="available" if s=="QQQ" else "HTTP 200 but no distributions for non-Nasdaq symbol"))
    for s,y in [("QLD",2016),("HYG",2012),("LQD",2012)]:
        lookup.append(dict(name=f"massive_{s}.csv",url=f"https://api.massive.com/stocks/v1/dividends?ticker={s}&ex_dividend_date.gte={y}-01-01&ex_dividend_date.lte={y}-12-31&limit=100",status="public-market MCP",note="discovered /stocks/v1/dividends with search_endpoints; saved response CSV"))
    lookup.extend([
        dict(name="qld_product.html",url="https://www.proshares.com/our-etfs/leveraged-and-inverse/qld",status=200,note="issuer page revealed distribution endpoint"),
        dict(name="qld_divs.html",url="https://accounts.profunds.com/etfdata/ByFund/QLD-historical_distributions.csv",status=404,note="guessed alternate issuer distribution link not available"),
        dict(name="proshares_QLD_2016.json",url="https://www.proshares.com/api/distributionsummary/?fund=QLD&year=2016",status=200,note="issuer per-unit distribution ledger")
    ])
    for row in lookup:
        if not row["name"]:
            continue
        p=DATA/"raw"/row["name"]
        row["bytes"]=p.stat().st_size
        row["sha256"]=sha256(p.read_bytes()).hexdigest()
        row["saved_utc"]=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()
    # A copied file has the archive extraction timestamp. Preserve the acquisition receipt.
    receipt = DATA / "sources.csv"
    records = pd.DataFrame(lookup)
    if receipt.exists():
        saved = pd.read_csv(receipt)
        pd.testing.assert_frame_equal(saved[["url", "sha256"]], records[["url", "sha256"]].fillna(float("nan")))
    else:
        records.to_csv(receipt, index=False)


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else DATA/"v1_prices.csv")
