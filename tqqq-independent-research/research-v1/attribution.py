"""Post-selection exposure decomposition, no re-selection."""
import json
import numpy as np
import pandas as pd
from study import OUT,orders,signals,simulate

def main():
    p = pd.read_csv("data/prices.csv",parse_dates=["Date"],index_col="Date")
    sel=json.loads((OUT/"selection.json").read_text())
    name=sel["winner"]
    h=p.loc["2018":"2025"]
    sig=signals(p.QQQ)
    o=orders(h,sig,name,{},0)
    a=simulate(h,o,.0005)
    avg=a.w.mean()
    b=simulate(h,orders(h,sig,"HINDSIGHT",{"HINDSIGHT":avg},0),.0005)
    records=[]
    rr=h.pct_change().fillna(0)
    years=(h.index[-1]-h.index[0]).days/365.2425
    for key,ac in [(name,a),("HINDSIGHT",b)]:
        wt=ac.w.shift().fillna(0)
        excess=rr.TQQQ-rr.BIL
        constant=rr.BIL+avg*excess
        timing=(wt-avg)*excess
        gross=constant+timing
        drag=np.log1p(gross)-gross
        fees=np.log1p(ac.ret)-np.log1p(gross)
        assert abs((constant+timing+drag+fees-np.log1p(ac.ret)).abs().max())<1e-12
        records.append(dict(name=key,constant=constant.sum()/years,timing=timing.sum()/years,
                            log_drag=drag.sum()/years,fee=fees.sum()/years,
                            log_growth=np.log1p(ac.ret).sum()/years,CAGR=np.expm1(np.log1p(ac.ret).sum()/years),
                            mean_w=ac.w.mean()))
    pd.DataFrame(records).to_csv(OUT/"attribution.csv",index=False)
    qret=p.QQQ.pct_change()
    forecast=qret.rolling(21).std().shift(1)*np.sqrt(252)
    trades=o.dropna().index
    # Return from this execution close through next execution close belongs to this signal.
    obs=[]
    for t,u in zip(trades[:-1],trades[1:]):
        r=qret.loc[t:u].iloc[1:]
        obs.append(dict(date=t,forecast=forecast[t],realized=r.std()*np.sqrt(252),
                        forward_qqq=(1+r).prod()-1,weight=o.loc[t,"TQQQ"]))
    m=pd.DataFrame(obs)
    m["bin"]=pd.qcut(m.forecast,3,labels=["low","mid","high"])
    m.to_csv(OUT/"monthly_risk.csv",index=False)
    print(m.groupby("bin",observed=True).mean(numeric_only=True))
    print(m[["forecast","realized","forward_qqq"]].rank().corr())
if __name__=="__main__":
    main()
