"""Disentangle the contribution of owning gold from diversification and execution."""
import numpy as np
import pandas as pd
from pathlib import Path
from strategies import table,build,scheduled
from ledger import simulate

def explain(prices, target, index, folder):
    px=prices.loc[index]
    schedule=scheduled(index,target,np.asarray(['M']*target.shape[1]))
    ret,turn,w=simulate(px.to_numpy(),schedule,.0005)
    move=px.pct_change().iloc[1:].to_numpy()
    asset_log=np.log1p(move)
    contrib=w[:-1]*asset_log[:,None,:]
    gross=np.log1p((w[:-1]*move[:,None,:]).sum(axis=2))
    diversity=gross-contrib.sum(axis=2)
    assert diversity.min()>-1e-10
    fee=np.log1p(ret).sum(axis=0)-gross.sum(axis=0)
    asset=contrib.sum(axis=0)
    static=w[:-1].mean(axis=0)@asset_log.sum(axis=0)
    frame=pd.DataFrame(asset,columns=prices.columns,index=keys)
    frame['constant_log']=static
    frame['active_log']=asset.sum(axis=1)-static
    frame['jensen']=diversity.sum(axis=0)
    frame['fee']=fee
    frame['net']=np.log1p(ret).sum(axis=0)
    np.testing.assert_allclose(frame[['constant_log','active_log','jensen','fee']].sum(axis=1),frame.net)
    frame['maxdd']=np.max(1-np.exp(np.cumsum(np.log1p(ret),axis=0)-
        np.maximum.accumulate(np.cumsum(np.log1p(ret),axis=0),axis=0).clip(min=0)),axis=0)
    frame['period_return']=np.expm1(frame.net)
    frame['cagr']=np.expm1(frame.net*365.2425/(index[-1]-index[0]).days)
    frame['annual_factor']=252/len(ret)
    frame.to_csv(folder,index_label='rule')
    returns=px.pct_change().iloc[1:]
    tail=returns.TQQQ<=returns.TQQQ.quantile(.05)
    return dict(segment=folder.stem,days=len(index),gold_total=px.GLD.iloc[-1]/px.GLD.iloc[0]-1,
        corr=returns.GLD.corr(returns.TQQQ),tail_mean=returns.GLD[tail].mean(),up_fraction=(returns.GLD[tail]>0).mean(),
        tail_n=tail.sum(),tbill_tail_mean=returns.BIL[tail].mean())

keys=['TQQQ_70','BgoldFixM','V21M','BgoldM','BtrendGoldM','TmaM']
if __name__=='__main__':
    prices=table('data/prices.csv')
    cat,targets=build(prices,True)
    sub=targets[:,cat.index.get_indexer(keys)]
    rows=[]
    for label,start,end in [('early','2011','2017'),('history','2018','2025'),('reserved','2026','2026-11')]:
        idx=prices.loc[start:end].index
        rows.append(explain(prices,sub[prices.index.get_indexer(idx)],idx,Path('out')/f'sleeve_{label}.csv'))
    pd.DataFrame(rows).to_csv('out/sleeve_correlation.csv',index=False)
