"""Post-lock risk transfer check for two observed gold configurations."""
import numpy as np
import pandas as pd
from ledger import simulate
from strategies import table
from run import summary

def transfer():
    history=pd.read_csv('out/history/match_roots.csv')
    pairs=history[history.name.isin(['BgoldM','BtrendGoldM'])&(history.mix=='TQQQ_GLD')]
    assert len(pairs)==4
    p=table('data/prices.csv').loc['2026-01':'2026-11',['TQQQ','GLD']]
    target=pairs.weight.to_numpy()
    orders=np.full((len(p),len(pairs),2),np.nan)
    orders[~p.index.to_period('M').duplicated()]=np.c_[target,1-target]
    ret,turn,w=simulate(p.to_numpy(),orders,.0005)
    s=summary(p.index,pairs.name+'_'+pairs.metric,ret,turn,w)
    s['locked_weight']=target
    s['return_period']=s.wealth/100000-1
    s.to_csv('out/reserved/transferred.csv',index=False)
    base=pd.read_csv('out/reserved/summary.csv')
    b=base.query('scenario=="base"').copy()
    b['return_period']=b.wealth/100000-1
    b.drop(columns=['cagr','log252','scenario']).to_csv('out/reserved/period.csv',index=False)
if __name__=='__main__':
    transfer()
