"""The 16 result-inspired challenges specified in B_PROTOCOL.md."""
import numpy as np
import pandas as pd

def add_experiments(add,p,opt,r,sig,v):
    def policy(key,w,gold=0.,f='W'):
        add('B'+key+f,'B',f,{'TQQQ':w,'GLD':(1-w)*gold})
    def gate(state):
        return .35+.65*state.astype(float)
    for freq in 'MW':
        policy('goldFix',.7,1.,freq)
    policy('gold',v,1.,'M')
    policy('half',v,.5,'M')
    implied=opt.VXN/100
    vi=(.4/(3*implied)).clip(upper=1).fillna(v)
    trend=gate(p.QQQ>p.QQQ.rolling(200).mean())
    breadth=gate((p.RSP/p.SPY).diff(63)>0)
    credit=gate((p.HYG/p.LQD).diff(63)>0)
    reverse=.5+.5*(p.QQQ.diff(5)<0)
    floor=(1-(1-p.QQQ/p.QQQ.rolling(126).max())/.2).clip(0,1)
    pool=pd.concat([v,vi,trend*v,breadth*v,reverse*v,floor],axis=1)
    policy('risk',pool.iloc[:,:3].mean(axis=1))
    policy('six',pool.mean(axis=1))
    policy('median',pool.median(axis=1))
    policy('highyield',gate((p.HYG/p.BIL).diff(63)>0)*v)
    returns=p.pct_change(fill_method=None)
    spread=returns.HYG-.5*(returns.IEF+returns.BIL)
    policy('hedge',gate(spread.rolling(63).sum()>0)*v)
    policy('shock',.65+.35*(p.QQQ.pct_change(5)<-sig*np.sqrt(5/252)))
    policy('smooth',reverse.rolling(5).mean())
    calibrated=implied*(sig/implied).shift(1).rolling(252).median()
    policy('cal',(.4/(3*calibrated)).clip(upper=1).fillna(v))
    policy('blend',(.4/(1.5*(calibrated+sig))).clip(upper=1).fillna(v))
    policy('phase',(trend*v).rolling(21).mean())
    policy('trendGold',trend*v,.5,'M')
    policy('vote',v*(trend+breadth+credit)/3,0.,'M')
