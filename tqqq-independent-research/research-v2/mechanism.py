"""Post-result, non-tradable attribution, matched shocks and exposure timing diagnostics."""
from pathlib import Path
import numpy as np
import pandas as pd
from strategies import table
from ledger import simulate

OUT=Path('out/history')
keys=['V21M','V21W','V21D','TmaM','ThardM','XbreadthW','RrevW','BgoldM','BgoldFixM',
      'BtrendGoldM','AgoldW','TQQQ_70','BAL_60','dyn40','sta40','vol40','TQQQ','QQQ','QLD']
def load():
    px=table('data/prices_through_2025.csv').loc['2018':]
    with np.load(OUT/'base.npz') as a:
        pick=[list(a['names']).index(k) for k in keys]
        orders=a['orders'][:,pick]
        ret,turn,w=simulate(px.to_numpy(),orders,.0005)
        np.testing.assert_allclose(ret,a['ret'][:,pick],atol=1e-14)
    return px,orders,pd.DataFrame(ret,index=px.index,columns=keys),w

def counterfactual(px,w,ret):
    # Replay actual weights as fixed one-step decisions, never feed generated shocks to trading code.
    z=px.pct_change().iloc[1:]
    base=z.BIL.to_numpy()
    x=(z.TQQQ-z.BIL).to_numpy()
    amplitude=abs(x-x.mean())
    normalized_var=amplitude**2/np.mean(amplitude**2)
    rows=[]
    for k in ['V21M','V21W','V21D','TmaM','XbreadthW','RrevW']:
        wt=w[:-1,keys.index(k),0]
        avg=wt.mean()
        gross=base+wt*x
        fees=(np.log1p(ret[k]).sum()-np.log1p(gross).sum())*252/len(x)
        for scenario,mu in [('flat0',0.),('flat30',.30/252),('paid_risk',.30/252*normalized_var)]:
            def expectation(weight):
                up=base+weight*(mu+amplitude)
                down=base+weight*(mu-amplitude)
                assert down.min()>-1
                return (np.log1p(up)+np.log1p(down)).mean()*126
            diff=expectation(wt)-expectation(avg)
            rows.append(dict(name=k,world=scenario,mean_weight=avg,expected_edge=diff,
                             fees=fees,net_vs_free=diff+fees))
    pd.DataFrame(rows).to_csv(OUT/'symmetric.csv',index=False)

def attribution(px,w,ret):
    r=px.pct_change().iloc[1:].to_numpy()
    rows=[]
    for i,k in enumerate(keys):
        x=w[:-1,i]
        gross=(x*r).sum(axis=1)
        arithmetic=gross.sum()
        static=x.mean(axis=0)@r.sum(axis=0)
        comp=(np.log1p(gross)-gross).sum()
        fees=np.log1p(ret[k]).sum()-np.log1p(gross).sum()
        assert fees<=1e-10
        rows.append(pd.Series(dict(constant=static,timing=arithmetic-static,drag=comp,fees=fees,
                                   log_growth=arithmetic+comp+fees),name=k)*252/len(ret))
    pd.DataFrame(rows).to_csv(OUT/'accounting.csv')

def displacement(px,orders):
    rows=[]
    for k in ['V21M','TmaM','BgoldM','BtrendGoldM','XbreadthW','RrevW']:
        base=orders[:,keys.index(k)]
        trade=np.isfinite(base[:,0])
        num=trade.sum()
        arr=np.full((len(px),num,len(px.columns)),np.nan)
        for i in range(num):
            arr[trade,i]=np.roll(base[trade],i,axis=0)
        ret,_,_=simulate(px.to_numpy(),arr,.0005)
        for i,growth in enumerate(252*np.log1p(ret).mean(axis=0)):
            rows.append(dict(name=k,offset=i,log252=growth))
    pd.DataFrame(rows).to_csv(OUT/'rotation.csv',index=False)

def compare(ret):
    log=np.log1p(ret)
    year=log.index.year
    pairs=[('BgoldM','V21M'),('BgoldM','BgoldFixM'),('V21M','TQQQ_70'),('BgoldFixM','TQQQ_70'),
           ('BtrendGoldM','BgoldM'),('TmaM','V21M'),('AgoldW','V21W'),('RrevW','V21M'),
           ('XbreadthW','QQQ'),('dyn40','sta40'),('V21M','TQQQ'),('BgoldM','QLD')]
    rows=[]
    # Circular paired bootstrap shared across fixed comparisons. Conditional post-selection diagnostic.
    rng=np.random.default_rng(20261213)
    n=len(log)
    length=63
    starts=rng.integers(0,n,size=(3000,int(np.ceil(n/length))))
    lengths=np.full(starts.shape[1],length)
    lengths[-1]=n-(len(lengths)-1)*length
    for a,b in pairs:
        d=log[a]-log[b]
        total=d.groupby(year).sum()
        cum=np.r_[0,np.cumsum(np.tile(d,2))]
        draws=(cum[starts+lengths]-cum[starts]).sum(axis=1)*252/n
        low,high=np.quantile(draws,[.025,.975])
        rows.append(dict(pair=a+'-'+b,annual_log=d.mean()*252,low=low,high=high,
              won=sum(total>0),best=total.idxmax(),ex_year=252*d[year!=total.idxmax()].mean(),
              ex_5=252*d.drop(d.nlargest(5).index).mean(),pre24=252*d[year<2024].mean(),
              ex20_22=252*d[(year!=2020)&(year!=2022)].mean()))
    pd.DataFrame(rows).to_csv(OUT/'contrasts.csv',index=False)
    four=log[['BgoldM','BgoldFixM','V21M','TQQQ_70']]
    parts=pd.DataFrame(dict(baseline=four.TQQQ_70,change_asset=four.BgoldFixM-four.TQQQ_70,
        change_policy=four.V21M-four.TQQQ_70,
        interaction=four.BgoldM-four.V21M-four.BgoldFixM+four.TQQQ_70))
    np.testing.assert_allclose(parts.sum(axis=1),four.BgoldM,atol=1e-14)
    parts.groupby(year).sum().to_csv(OUT/'factorial.csv')
    periods=[]
    for k in keys:
        x=log[k]
        for i in range(2018,2024):
            y=x[(year>=i)&(year<i+3)]
            periods.append(dict(name=k,first=i,last=i+2,three_year_cagr=np.expm1(y.sum()/3)))
    pd.DataFrame(periods).to_csv(OUT/'windows.csv',index=False)

if __name__=='__main__':
    px,orders,ret,w=load()
    counterfactual(px,w,ret)
    attribution(px,w,ret)
    displacement(px,orders)
    compare(ret)
