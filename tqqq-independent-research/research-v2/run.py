"""Reproduce phase A and optional phase B, separately for historical or reserved replay."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from ledger import simulate
from strategies import build,scheduled,table

def select(frame,turnover,catalog,years):
    choices=[]
    for year in years:
        mask=frame.index.year<year
        r=frame.loc[mask]
        n_years=(r.index[-1]-r.index[0]).days/365.2425
        score=pd.DataFrame(dict(vol=r.std()*np.sqrt(252),turn=turnover.loc[mask].sum()/n_years,
                                growth=np.log1p(r).mean()*252))
        for which,ids in [('dyn',~catalog.family.isin(['S','B'])),('sta',catalog.family=='S'),('vol',catalog.family=='V')]:
            pool=score.loc[ids].sort_index()
            for limit in [25,40,55]:
                fit=pool.loc[(pool.vol<=limit/100)&(pool.turn<=6)]
                chosen=fit.growth.idxmax() if len(fit) else pool.vol.idxmin()
                choices.append(dict(year=year,selector=which+str(limit),chosen=chosen,n_fit=len(fit),
                                    **pool.loc[chosen].to_dict()))
    return pd.DataFrame(choices)

def add_selectors(index,catalog,targets,orders,choices):
    names=choices.selector.unique()
    dynamic=np.empty((len(index),len(names),orders.shape[-1]))
    for yr,rows in choices.groupby('year'):
        time=np.where(index.year==yr)[0]
        ids=catalog.index.get_indexer(rows.set_index('selector').loc[names,'chosen'])
        assert min(ids)>=0
        dynamic[time]=orders[np.ix_(time,ids)]
        dynamic[time[0]]=targets[time[0],ids]
    return np.concatenate([orders,dynamic],axis=1),catalog.index.tolist()+list(names)

def at_open(px,op,orders):
    # Overnight drift then intraday return. Mark the first funded close too.
    levels=np.stack([op,px],axis=1).reshape(-1,px.shape[1])
    instructions=np.full((len(levels),*orders.shape[1:]),np.nan)
    instructions[::2]=orders
    ret,turn,weights=simulate(levels,instructions,.0005)
    return (1+ret[::2])*(1+ret[1::2])-1,turn[::2],weights[1::2]

def summary(dates,names,ret,turn,w):
    capital=(1+ret).cumprod(axis=0)
    peak=np.maximum.accumulate(capital,axis=0).clip(min=1)
    dd=1-capital/peak
    run=np.zeros(ret.shape[1])
    longest=run.copy()
    for day in dd:
        run=(run+1)*(day>0)
        longest=np.maximum(longest,run)
    years=(dates[-1]-dates[0]).days/365.2425
    k=int(np.ceil(.05*len(dates)))
    return pd.DataFrame(dict(name=names,wealth=capital[-1]*100000,cagr=capital[-1]**(1/years)-1,
            vol=ret.std(axis=0,ddof=1)*np.sqrt(252),es=-np.partition(ret,k,axis=0)[:k].mean(axis=0),
            dd=dd.max(axis=0),worst=ret.min(axis=0),underwater=longest,turn=turn.sum(axis=0)/years,
            tqqq=w[:,:,0].mean(axis=0),log252=np.log1p(ret).mean(axis=0)*252))

def frontier(summary):
    rows=[]
    for costs,frame in summary.groupby('scenario'):
        static=frame.loc[frame.family=='S']
        for _,row in frame.iterrows():
            record=dict(scenario=costs,name=row['name'])
            for risk in ['vol','es','dd']:
                near=static.loc[(static[risk]-row[risk]).abs().idxmin()]
                feasible=static[static[risk]<=row[risk]+1e-12]
                record[risk+'_near']=near['name']
                record[risk+'_gap']=row[risk]-near[risk]
                record[risk+'_premium']=row.cagr-near.cagr
                if len(feasible):
                    best=feasible.loc[feasible.cagr.idxmax()]
                    record[risk+'_best']=best['name']
                    record[risk+'_edge']=row.cagr-best.cagr
                record[risk+'_efficient']=not ((frame.cagr>row.cagr+1e-12)&(frame[risk]<=row[risk])).any()
            measures=['vol','dd','es','turn']
            dif=frame[measures].to_numpy()-row[measures].to_numpy(dtype=float)
            gain=frame.cagr.to_numpy()-row.cagr
            dominates=(gain>=-1e-12)&(dif<=1e-12).all(axis=1)&((gain>1e-12)|(dif< -1e-12).any(axis=1))
            record['joint_efficient']=not dominates.any()
            rows.append(record)
    return pd.DataFrame(rows)

def main(reserved=False,extra=False):
    folder=Path('out')/('reserved' if reserved else 'history')
    folder.mkdir(exist_ok=True,parents=True)
    end='2026-11-30' if reserved else '2025-12-31'
    start='2026' if reserved else '2018'
    prices=table('data/prices.csv').loc[:end]
    assert prices.columns[0]=='TQQQ' and prices.index[-1]==pd.Timestamp(end)
    cat,targets=build(prices,extra)
    cat.to_csv(folder/'catalog.csv')
    train=prices.loc['2011':'2025']
    idx=prices.index.get_indexer(train.index)
    train_orders=scheduled(train.index,targets[idx],cat.freq)
    ret,turn,w=simulate(train.to_numpy(),train_orders,.0005)
    summary(train.index,cat.index,ret,turn,w).to_csv(folder/'all_period.csv',index=False)
    frame=pd.DataFrame(ret,columns=cat.index,index=train.index)
    trades=pd.DataFrame(turn,columns=cat.index,index=train.index)
    if not reserved:
        frame.to_csv(folder/'training.csv.gz',compression=dict(method='gzip',mtime=0))
        trades.to_csv(folder/'trades.csv.gz',compression=dict(method='gzip',mtime=0))
    choices=select(frame,trades,cat,[2026] if reserved else range(2018,2026))
    choices.to_csv(folder/'choices.csv',index=False)
    def instructions(panel,cube):
        p=panel.loc[start:end]
        t=cube[-len(p):]
        fixed=scheduled(p.index,t,cat.freq)
        orders,names=add_selectors(p.index,cat,t,fixed,choices)
        return p,orders,names
    p,orders,names=instructions(prices,targets)
    annual=[]
    records=[]
    checks=['base','zero','high','lag','open','cash']
    if Path('data/corrected.csv').exists():
        checks.append('corrected')
    for scenario in checks:
        if scenario=='open':
            op=table('data/open.csv').loc[p.index,p.columns]
            ret,turn,w=at_open(p.to_numpy(),op.to_numpy(),orders)
        elif scenario in ('cash','corrected'):
            alt=table(f'data/{scenario}.csv').loc[:end,prices.columns]
            assert alt.index.equals(prices.index)
            altp,altorders,_=instructions(alt,build(alt,extra)[1])
            ret,turn,w=simulate(altp.to_numpy(),altorders,.0005)
        else:
            o=orders
            if scenario=='lag':
                o=np.full_like(orders,np.nan)
                o[1:]=orders[:-1]
            ret,turn,w=simulate(p.to_numpy(),o,dict(zero=0.,high=.0025).get(scenario,.0005))
        if scenario=='base':
            np.savez_compressed(folder/'base.npz',dates=p.index.strftime('%Y-%m-%d').to_numpy(dtype=str),
                    assets=np.asarray(p.columns,dtype=str),names=np.asarray(names,dtype=str),orders=orders,ret=ret,turn=turn)
            daily=pd.DataFrame(ret,index=p.index,columns=names)
            ((1+daily).groupby(p.index.year).prod()-1).to_csv(folder/'annual.csv')
            pd.DataFrame(w.mean(axis=0),index=names,columns=p.columns).to_csv(folder/'weights.csv')
        records.append(summary(p.index,names,ret,turn,w).assign(scenario=scenario))
    combined=pd.concat(records,ignore_index=True)
    combined['family']=combined.name.map(cat.family).fillna('selector')
    combined.to_csv(folder/'summary.csv',index=False)
    frontier(combined).to_csv(folder/'frontier.csv',index=False)
    print('Completed',folder,len(cat),len(combined))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--reserved',action='store_true')
    ap.add_argument('--extra',action='store_true')
    args=ap.parse_args()
    main(args.reserved,args.extra)
