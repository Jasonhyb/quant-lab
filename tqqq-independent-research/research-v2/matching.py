"""Ex post continuous risk matching on historical ETF deployment segment."""
import numpy as np
import pandas as pd

from inference import draws
from ledger import simulate
from run import summary

OUT = "out/history/"
DYNAMIC = ["V21M", "TmaM", "AgoldW", "XbreadthW", "RrevW", "V21D"]
MIXES = {"TQQQ_BIL":("TQQQ", {"BIL":1.}), "QLD_BIL":("QLD", {"BIL":1.}),
         "TQQQ_BAL":("TQQQ", {"IEF":.5, "GLD":.5}), "TQQQ_GLD":("TQQQ", {"GLD":1.})}
METRICS = ["cagr","vol","es","dd","turn","log252"]


def replay(prices, mix, primary_w, return_daily=False):
    primary, complement = MIXES[mix]
    weights = pd.DataFrame(0., index=range(len(primary_w)), columns=prices.columns)
    weights[primary] = primary_w
    for asset, share in complement.items():
        weights[asset] = (1-primary_w)*share
    instructions = np.full((len(prices), *weights.shape), np.nan)
    instructions[~prices.index.to_period("M").duplicated()] = weights.to_numpy()
    ret, turn, post = simulate(prices.to_numpy(), instructions, .0005)
    if return_daily:
        return ret
    return summary(prices.index, weights.index, ret, turn, post)[METRICS]


def run_one(prices, mix, base):
    grid = np.linspace(0.,1.,101)
    scan = replay(prices, mix, grid).assign(weight=grid,mix=mix)
    benchmarks = dict(TQQQ_BIL="TQQQ_50",QLD_BIL="QLD_50",TQQQ_BAL="BAL_50")
    if mix in benchmarks:
        np.testing.assert_allclose(scan.loc[50,METRICS].astype(float),base.loc[benchmarks[mix],METRICS].astype(float),
                                   rtol=1e-10,atol=1e-13)
    if mix.startswith("TQQQ"):
        np.testing.assert_allclose(scan.loc[100,METRICS].astype(float),base.loc["TQQQ",METRICS].astype(float),
                                   rtol=1e-10,atol=1e-13)
    jobs, failures = [], []
    available = DYNAMIC + [n for n in ("BgoldM","BtrendGoldM") if n in base.index]
    for name in available:
        row = base.loc[name]
        for metric in ["vol","es"]:
            x = scan[metric].to_numpy() - row[metric]
            metadata = dict(name=name,mix=mix,metric=metric,risk_target=row[metric],
                            grid_min=scan[metric].min(),grid_max=scan[metric].max(),
                            **{"dynamic_"+m:row[m] for m in METRICS})
            near = np.abs(x)<1e-13
            brackets = [(g,g) for g in grid[near]]
            flips = (x[:-1]*x[1:] < 0) & ~near[:-1] & ~near[1:]
            brackets += [(grid[i],grid[i+1]) for i in np.flatnonzero(flips)]
            if not brackets:
                failures.append(dict(**metadata,status="no bracket in [0,1]"))
            for lo,hi in brackets:
                jobs.append(dict(**metadata,lo=lo,hi=hi))
    if not jobs:
        return scan, pd.DataFrame(failures)

    roots = pd.DataFrame(jobs)
    lo = roots.lo.to_numpy().copy()
    hi = roots.hi.to_numpy().copy()
    target = roots.risk_target.to_numpy()
    col_id = [METRICS.index(metric) for metric in roots.metric]
    row_id = np.arange(len(roots))
    def signed(w):
        return replay(prices,mix,w).to_numpy()[row_id,col_id] - target
    sign_lo = np.sign(signed(lo))
    for _ in range(27):
        mid = (lo+hi)/2
        same = np.sign(signed(mid)) == sign_lo
        lo = np.where(same,mid,lo)
        hi = np.where(same,hi,mid)
    matched_weight = (hi+lo)/2
    matched = replay(prices,mix,matched_weight)
    errors = matched.to_numpy()[row_id,col_id] - target
    assert np.abs(errors).max() < 1e-8
    roots = pd.concat([roots,matched.add_prefix("static_")],axis=1)
    roots = roots.assign(weight=matched_weight,risk_error=errors,status="matched",
                         cagr_edge=roots.dynamic_cagr-roots.static_cagr)
    return scan,pd.concat([roots,pd.DataFrame(failures)],ignore_index=True)


def conditional_intervals(prices, roots):
    with np.load(OUT+"base.npz",allow_pickle=False) as f:
        dates = pd.to_datetime(f["dates"].astype(str))
        assert dates.equals(prices.index)
        net = pd.DataFrame(f["ret"],index=dates,columns=f["names"].astype(str))
    aligned = []
    cols = []
    for mix,subset in roots.loc[roots.status=="matched"].groupby("mix",sort=False):
        static = replay(prices,mix,subset.weight.to_numpy(),return_daily=True)
        dyn = net[subset.name.tolist()].to_numpy()
        aligned.append(np.log1p(dyn)-np.log1p(static))
        cols.append(subset[["name","metric","mix","weight"]].reset_index(drop=True))
    x = np.concatenate(aligned,axis=1)
    means = x.mean(axis=0)*252
    bootstrap = draws(x,63)
    se = bootstrap.std(axis=0,ddof=1)
    assert np.all(se>1e-12)
    max_stats = np.max(np.abs((bootstrap-means)/se),axis=1)
    critical = np.quantile(max_stats,.95)
    out = pd.concat(cols,ignore_index=True)
    out = out.assign(log252_edge=means,bootstrap_se=se,
                     sim95_lower=means-critical*se,sim95_upper=means+critical*se,
                     critical=critical, family_n=len(means),B=len(bootstrap))
    out.to_csv(OUT+"match_intervals.csv",index=False)


if __name__ == "__main__":
    prices = pd.read_csv("data/prices_through_2025.csv",index_col="Date",parse_dates=True).loc["2018":"2025"]
    assert prices.index[-1]==pd.Timestamp("2025-12-31") and prices.columns[0]=="TQQQ"
    raw = pd.read_csv(OUT+"summary.csv")
    base = raw.loc[raw.scenario=="base"].set_index("name")
    grids,results = [],[]
    for mix in MIXES:
        grid,result=run_one(prices,mix,base)
        grids.append(grid)
        results.append(result)
    pd.concat(grids,ignore_index=True).to_csv(OUT+"match_grid.csv",index=False)
    out=pd.concat(results,ignore_index=True)
    out.to_csv(OUT+"match_roots.csv",index=False)
    conditional_intervals(prices,out)
    print(out.status.value_counts().to_string())
