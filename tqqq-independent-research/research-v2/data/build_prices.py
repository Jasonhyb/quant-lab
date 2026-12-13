"""Construct adjusted-close panels from raw snapshots without network use."""
from pathlib import Path
import json
import pandas as pd
from fetch_charts import TICKERS

DATA=Path(__file__).resolve().parent


def market_dates(timestamps):
    return (pd.to_datetime(timestamps,unit="s",utc=True).tz_convert("America/New_York")
            .normalize().tz_localize(None).rename("Date"))


def chart(symbol):
    j=json.loads((DATA/"raw"/(symbol+".json")).read_text())["chart"]
    assert j["error"] is None
    r=j["result"][0]
    assert r["meta"]["symbol"]==symbol and r["meta"]["currency"]=="USD"
    ix=market_dates(r["timestamp"])
    assert ix.is_unique and ix.is_monotonic_increasing
    df=pd.DataFrame(r["indicators"]["quote"][0],index=ix)
    df["adjclose"]=r["indicators"]["adjclose"][0]["adjclose"]
    assert df.notna().all().all()
    assert (df[["high","low","open","close","adjclose"]]>0).all().all()
    return df,r.get("events",{})


def main():
    charts={s:chart(s) for s in TICKERS}
    prices=pd.DataFrame({s:frame.adjclose for s,(frame,_) in charts.items()})
    opens=pd.DataFrame({s:df.adjclose*df.open/df.close for s,(df,_) in charts.items()})
    ledger={}
    for symbol,(df,events) in charts.items():
        due=pd.Series(0., index=df.index)
        for kind in ["dividends","capitalGains"]:
            for event in events.get(kind,{}).values():
                day=market_dates([event["date"]])[0]
                assert day in df.index
                due.loc[day]+=event["amount"]
        dividend_return=(df.close+due)/df.close.shift()
        ledger[symbol]=df.adjclose.iloc[0]*dividend_return.fillna(1.).cumprod()
    opens.to_csv(DATA/"open.csv")
    pd.DataFrame(ledger).to_csv(DATA/"cash.csv")
    ix=prices.index
    assert ix.min()==pd.Timestamp("2009-01-02") and ix.max()==pd.Timestamp("2026-11-30")
    assert prices.drop(columns="TQQQ").notna().all().all()
    assert prices.TQQQ.first_valid_index()==pd.Timestamp("2010-02-11")
    assert prices.loc["2010-02-11":].notna().all().all()
    prices.to_csv(DATA/"prices.csv")
    prices.loc[:"2025-12-31"].to_csv(DATA/"prices_through_2025.csv")
    prices.loc["2026-01-01":].to_csv(DATA/"prices_2026_reserved.csv")


if __name__=="__main__":
    main()
