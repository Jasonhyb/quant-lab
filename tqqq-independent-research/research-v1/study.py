"""Pre-registered research runner. python study.py from project root."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from engine import simulate, ASSETS

OUT = Path("results")
PERIODS = {"development": ("2011", "2017"), "holdout": ("2018", "2025"),
           "full": ("2011", "2025")}
STATIC = {"ONE_THIRD": 1/3, "TWO_THIRDS": 2/3}

def signals(q):
    ret = q.pct_change(fill_method=None)
    trends = {n: (q > q.rolling(n).mean()).astype(float).where(q.rolling(n).count().eq(n))
              for n in (126, 200, 252)}
    risk = {n: ret.rolling(n).std() * np.sqrt(252) * 3 for n in (21, 63)}
    s = {f"T{n}": val for n,val in trends.items()}
    for n in risk:
        for b in (25,40):
            s[f"V{n}_{b}"] = (b / 100 / risk[n]).clip(upper=1)
    for n in (126,200):
        for v in risk:
            s[f"C{n}_{v}"] = trends[n] * s[f"V{v}_40"]
    return pd.DataFrame(s).shift(1)

def orders(p, sig, name, fixed, delay):
    frame = pd.DataFrame(np.nan,index=p.index,columns=ASSETS)
    first = p.index[~p.index.to_period("M").duplicated()]
    if name in ASSETS:
        frame.iloc[0] = [float(a == name) for a in ASSETS]
    else:
        weight = sig.loc[first,name].to_numpy() if name in sig else np.full(len(first),fixed[name])
        assert np.isfinite(weight).all()
        frame.loc[first] = np.column_stack([weight,np.zeros(len(first)),1-weight])
    return frame.shift(delay)

def stats(path):
    r = path.ret
    eq = (1+r).cumprod()
    # First cost is paid at inception. Include the initial unit in the high water mark.
    years = ((r.index[-1]-r.index[0]).days)/365.2425
    return dict(cagr=eq.iloc[-1]**(1/years)-1,
                mdd=(1-eq/eq.cummax().clip(lower=1)).max(),
                vol=r.std()*np.sqrt(252),turn_pa=path.turn.sum()/years,
                mean_w=path.w.mean(),terminal_100k=1e5*eq.iloc[-1])

def main(prices_file="data/prices.csv", output=OUT):
    output.mkdir(parents=True,exist_ok=True)
    prices = pd.read_csv(prices_file,parse_dates=["Date"],index_col="Date")
    sig = signals(prices.QQQ)
    rows = []
    fixed = STATIC.copy()
    def run(period, name, bp=5, delay=0):
        start,end = PERIODS[period]
        p = prices.loc[start:end]
        o = orders(p,sig,name,fixed,delay)
        path = simulate(p,o,bp/10000)
        summary = stats(path)
        rows.append(dict(period=period,name=name,bp=bp,delay=delay,**summary))
        return o,path,summary
    dev = {n:run("development",n) for n in sig}
    eligible = [n for n in sig if dev[n][2]["mdd"] <= .45]
    winner = sorted(eligible,key=lambda n:(-dev[n][2]["cagr"],n))[0] if eligible else min(dev,key=lambda n:(dev[n][2]["mdd"],n))
    fixed["MATCH"] = dev[winner][2]["mean_w"]
    (output/"selection.json").write_text(json.dumps(dict(winner=winner,match_weight=fixed["MATCH"],eligible=eligible),indent=2))
    for period in PERIODS:
        returns = {}
        for n in [*sig,*ASSETS,*fixed]:
            o,path,_ = dev[n] if period == "development" and n in dev else run(period,n)
            returns[n] = path.ret
            if period=="full" and n==winner:
                o.to_csv(output/"selected_target.csv")
                path.to_csv(output/"selected_path.csv")
        pd.DataFrame(returns).to_csv(output/f"{period}_returns.csv")
    for n in [winner,"QQQ","MATCH"]:
        for bp,delay in [(0,0),(25,0),(5,1)]:
            run("holdout",n,bp,delay)
    pd.DataFrame(rows).to_csv(output/"summary.csv",index=False)
if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--prices", default="data/prices.csv")
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    main(args.prices,args.output)
