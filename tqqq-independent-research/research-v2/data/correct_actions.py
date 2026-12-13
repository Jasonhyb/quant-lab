"""Sensitivity panel using corroborated distributions; keep original series frozen."""
import json
import pandas as pd
from build_prices import DATA,TICKERS,chart,market_dates


def official():
    rows=json.loads((DATA/"raw/proshares_QLD_2016.json").read_text())
    return pd.Series({pd.Timestamp(r["ExDate"]):float(r["Dividend"]) for r in rows})


def dividend_replacements(s):
    if s=="QQQ":
        historic=pd.read_csv(DATA/"v1_qqq_events.csv",index_col="ex_date",parse_dates=True).cash_per_share
        rows=json.loads((DATA/"raw/nasdaq_QQQ.json").read_text())["data"]["dividends"]["rows"]
        frame=pd.DataFrame(rows)
        frame.index=pd.to_datetime(frame.exOrEffDate)
        new=frame.loc["2026-01-01"<=frame.index,"amount"].str.strip("$").astype(float)
        return pd.concat([historic,new[new.index<="2026-11-30"]]),2009,2026
    if s=="QLD":
        return official(),2016,2016
    records=pd.read_csv(DATA/"raw"/("massive_"+s+".csv"),index_col="ex_dividend_date",parse_dates=True)
    return records.split_adjusted_cash_amount,2012,2012


def main():
    corrected=pd.read_csv(DATA/"cash.csv",index_col="Date",parse_dates=True)
    checks=[]
    for s in ["QQQ","QLD","HYG","LQD"]:
        d,events=chart(s)
        dividends=pd.Series(0.,index=d.index)
        for group in ["dividends","capitalGains"]:
            for e in events.get(group,{}).values():
                dividends.loc[market_dates([e["date"]])[0]]+=e["amount"]
        independent,lo,hi=dividend_replacements(s)
        assert independent.index.is_unique and independent.index.isin(d.index).all()
        scope=(d.index.year>=lo)&(d.index.year<=hi)
        replacement=independent.reindex(d.index[scope],fill_value=0.)
        diffs=pd.DataFrame({"yahoo":dividends.loc[scope],"replacement":replacement})
        diffs=diffs.loc[(diffs.yahoo!=0)|(diffs.replacement!=0)].copy()
        diffs["symbol"]=s
        checks.append(diffs)
        dividends.loc[scope]=replacement
        total=(d.close+dividends)/d.close.shift()
        corrected[s]=d.adjclose.iloc[0]*total.fillna(1.).cumprod()
    corrected.to_csv(DATA/"corrected.csv",index_label="Date")
    pd.concat(checks).to_csv(DATA/"distribution_delta.csv",index_label="Date")
    # Source audit on completed calendar years; 2026 strategy results remain unobserved.
    annual=pd.read_csv(DATA/"annual_checks.csv")
    daily=corrected.loc[:"2025-12-31"].groupby(lambda t:t.year).last().pct_change()
    annual["corrected"]=annual.apply(lambda x:daily.loc[x.year,x.symbol],axis=1)
    annual["corrected_diff_bp"]=(annual.corrected-annual.reference)*1e4
    annual.to_csv(DATA/"annual_corrected.csv",index=False)
    q=official()
    nav=pd.read_csv(DATA/"raw/QLD_nav.csv",parse_dates=["Date"],date_format="%m/%d/%Y").set_index("Date").sort_index()
    nav=nav.NAV
    ret=(nav+q.reindex(nav.index,fill_value=0))/nav.shift()
    print("2016 QLD issuer NAV plus issuer cash",ret.loc["2016"].prod()-1)


if __name__=="__main__":
    main()
