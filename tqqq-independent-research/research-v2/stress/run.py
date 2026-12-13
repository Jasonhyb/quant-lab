"""Offline pre-inception stress study. Run with project stress directory as cwd."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path("results")
OUT.mkdir(exist_ok=True)
def yahoo(path, key):
    z=json.loads(Path("inputs",path).read_text())["chart"]["result"][0]
    d=pd.to_datetime(z["timestamp"],unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    field="adjclose" if key=="adjclose" else "quote"
    return pd.Series(z["indicators"][field][0][key],index=d,dtype=float).rename_axis("date")

def data():
    q=yahoo("QQQ.json","adjclose")
    t=yahoo("TQQQ.json","adjclose")
    irx=yahoo("irx_early.json","close").dropna()
    rates=pd.DataFrame(json.loads(Path("inputs/ny_effr.json").read_text())["refRates"])
    eff=rates.set_index(pd.to_datetime(rates.effectiveDate)).percentRate.astype(float).sort_index()
    assert eff.index.is_unique and q.index.is_unique and q.notna().all()
    merged=pd.concat([irx.loc[irx.index<eff.index.min()],eff]).sort_index()
    dates=q.index[:-1]-pd.Timedelta(days=1)
    rate=pd.Series(np.r_[np.nan,merged.reindex(dates,method='ffill').to_numpy()/100],index=q.index)
    days=q.index.to_series().diff().dt.days
    return q,t,rate,days

def stats(r):
    nav=(1+r).cumprod()
    years=(r.index[-1]-r.index[0]).days/365.2425
    dd=1-nav/nav.cummax().clip(lower=1)
    return {"total":nav.iloc[-1]-1,"terminal":nav.iloc[-1],"cagr":nav.iloc[-1]**(1/years)-1,"maxdd":dd.max(),
            "trough":str(dd.idxmax().date()),"start":str(r.index[0].date()),"end":str(r.index[-1].date()),"days":len(r)}

def account(risky,cash,target,frequency):
    period=risky.index.to_period("W-FRI" if frequency=="W" else "M")
    trade=~period.duplicated()
    if frequency=="buyhold": trade[1:]=False
    w=0.; turn=0.; rtn=[]
    for i,(u,v,t) in enumerate(zip(risky,cash,target)):
        gross=1+w*u+(1-w)*v if i else 1.
        marked=w*(1+u)/gross if i else 0.
        fraction=1.
        if trade[i]:
            # No prior risky or cash-sleeve units at opening; entering both costs on total purchase.
            if i==0:
                fraction=1/1.0005
                turn+=fraction
            else:
                for _ in range(7):
                    tr=abs(fraction*t-marked)+abs(fraction*(1-t)-(1-marked))
                    fraction=1-.0005*tr
                turn+=tr
            w=t
        else:
            w=marked
        rtn.append(gross*fraction-1)
    return pd.Series(rtn,index=risky.index),turn

def main():
    q,t,rate,days=data()
    r=q.pct_change()
    vol=(.40/(3*r.rolling(21).std()*np.sqrt(252))).clip(upper=1).shift()
    gate=(q>q.rolling(200).mean()).where(q.rolling(200).count()==200).shift()
    both=(gate*vol).astype(float)
    start=max(pd.Timestamp("2000-01-01"),both.first_valid_index())
    segments={"dotcom":(start,"2002-12-31"),"gfc":("2008","2008"),"whole":(start,"2025")}
    cash=rate*days/360-.0014*days/365
    rows=[]; validation=[]; yearly=[]
    for spread in [0.,.005,.015]:
        lev=3*r-2*(rate+spread)*days/360-.0095*days/365
        assert lev.dropna().min()>-1
        for segment,(a,b) in segments.items():
            for name,series,signal,freq in [
                ("QQQ",r,vol*0+1,"buyhold"),("proxy3x",lev,vol*0+1,"buyhold"),
                ("fixed_2of3",lev,vol*0+2/3,"M"),("V21_40_M",lev,vol,"M"),
                ("V21_40_W",lev,vol,"W"),("T200_V21_40_M",lev,both,"M")]:
                x=series.loc[a:b]
                assert x.notna().all() and cash.loc[x.index].notna().all() and signal.loc[x.index].notna().all()
                ret,turn=account(x,cash.loc[x.index],signal.loc[x.index],freq)
                rows.append(dict(segment=segment,name=name,spread_bp=round(10000*spread),**stats(ret),turn=turn))
                if segment=="whole" and spread==.005:
                    for year,yy in ret.groupby(ret.index.year):
                        yearly.append(dict(year=year,name=name,total=(1+yy).prod()-1))
        aligned=pd.concat([lev.rename("proxy"),t.pct_change().rename("actual")],axis=1).loc["2011":"2025"]
        assert aligned.notna().all().all()
        # Same initial close for NAVs, include all dated return pairs for tracking diagnostics.
        path=aligned.copy();path.iloc[0]=0
        d=aligned.proxy-aligned.actual
        validation.append(dict(spread_bp=round(10000*spread),corr=aligned.corr().iat[0,1],tracking_error=d.std()*np.sqrt(252),
             worst_abs_daily=d.abs().max(),worst_date=str(d.abs().idxmax().date()),
             proxy_cagr=stats(path.proxy)["cagr"],actual_cagr=stats(path.actual)["cagr"],
             proxy_dd=stats(path.proxy)["maxdd"],actual_dd=stats(path.actual)["maxdd"],n=len(d)))
    pd.DataFrame(rows).to_csv(OUT/"stress.csv",index=False)
    pd.DataFrame(yearly).to_csv(OUT/"annual.csv",index=False)
    pd.DataFrame(validation).to_csv(OUT/"validation.csv",index=False)
if __name__=="__main__": main()
