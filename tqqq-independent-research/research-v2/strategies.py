"""All policy inputs are lagged here. The account engine sees execution-date instructions."""
from pathlib import Path
import numpy as np
import pandas as pd

def table(file):
    return pd.read_csv(file,index_col='Date',parse_dates=True)

def features(prices):
    p=prices.shift(1)
    opt=table("options/options.csv").reindex(p.index)
    opt.loc[opt.index < '2013-11-01','VIX3M']=np.nan
    opt=opt.ffill(limit=3).shift(2)
    r=p.QQQ.pct_change(fill_method=None)
    sig=r.rolling(21).std()*np.sqrt(252)
    v=(.4/(3*sig)).clip(upper=1)
    return p,opt,r,sig,v

def build(prices,extra=False):
    p,opt,r,sig,v=features(prices)
    targets={}
    catalog=[]
    def add(name,family,freq,amounts):
        mix=pd.DataFrame(0.,columns=p.columns,index=p.index)
        for ticker,weight in amounts.items():
            mix[ticker]=weight
        for factor in ([1.] if family in ('S','B') else [1.,.4,.7]):
            key=name if factor==1 else f'{name}_x{int(factor*100)}'
            z=mix*factor
            z['BIL']+=1-z.sum(axis=1)
            assert key not in targets
            targets[key]=z.clip(lower=0).to_numpy()
            catalog.append((key,family,freq,factor))
    def t(name,family,freq,w):
        add(name,family,freq,{'TQQQ':w})
    add('BIL','S','H',{'BIL':1})
    for asset in ['TQQQ','QQQ','QLD']:
        add(asset,'S','H',{asset:1})
        for b in range(5,101,5):
            add(f'{asset}_{b}','S','M',{asset:b/100})
    for b in range(0,100,5):
        add(f'BAL_{b}','S','M',{'TQQQ':b/100,'GLD':(1-b/100)/2,'IEF':(1-b/100)/2})
    for key,w in [('one3',1/3),('two3',2/3),('match1',.8729409957557404)]:
        t(key,'S','M',w)
    for f in 'MWD':
        t('V21'+f,'V',f,v)
    t('V63W','V','W',(.4/(3*r.rolling(63).std()*np.sqrt(252))).clip(upper=1))
    t('VsquareW','V','W',v.pow(2))
    down=(r.clip(upper=0)**2).rolling(21).mean()*504
    t('VdownW','V','W',(.4/(3*np.sqrt(down))).clip(upper=1))
    def gate(condition):
        return .35+.65*condition.astype(float)
    for f in 'MW':
        t('Ivxn'+f,'I',f,(40/(3*opt.VXN)).clip(upper=1).fillna(v))
    a=gate(opt.VIX<=opt.VIX3M).where(opt[['VIX','VIX3M']].notna().all(axis=1),1.)
    t('IcurveW','I','W',a*v)
    t('IrawW','I','W',a)
    for key,ratio in [('credit',p.HYG/p.LQD),('breadth',p.RSP/p.SPY)]:
        ok=gate(ratio>ratio.shift(63))
        t('X'+key+'W','X','W',ok*v)
        t('X'+key+'RawW','X','W',ok)
    trend=p.QQQ>p.QQQ.rolling(200).mean()
    for f in 'MW':
        t('Tma'+f,'T',f,gate(trend)*v)
    t('TrelW','T','W',gate((p.QQQ/p.BIL).diff(126)>0)*v)
    t('ThardM','T','M',trend*v)
    rev=.5+.5*(p.QQQ.diff(5)<0)
    t('RrevW','R','W',rev)
    t('RrevVolW','R','W',rev*v)
    t('RmomVolW','R','W',(.5+.5*(p.QQQ.diff(5)>0))*v)
    floor=(1-(1-p.QQQ/p.QQQ.rolling(126).max())/.2).clip(0,1)
    for f in 'WD':
        t('Pfloor'+f,'P',f,floor)
    t('PbuyW','P','W',1-.5*floor)
    for key,asset in [('gold','GLD'),('bond','IEF')]:
        add('A'+key+'W','A','W',{'TQQQ':v,asset:1-v})
    add('AbalW','A','W',{'TQQQ':v,'IEF':(1-v)/2,'GLD':(1-v)/2})
    safe=['IEF','GLD','BIL']
    winner=p[safe].pct_change(126,fill_method=None).fillna(-1).idxmax(axis=1)
    for key,w in [('ArotW',v),('AfixW',.6)]:
        add(key,'A','W',{'TQQQ':w,**{s:(winner==s)*(1-w) for s in safe}})
    for f in 'MW':
        add('Lmix'+f,'L',f,{s:(1-abs(3*v-i)).clip(lower=0)
                               for i,s in enumerate(['BIL','QQQ','QLD','TQQQ'])})
    if extra:
        from phase_b import add_experiments
        add_experiments(add,p,opt,r,sig,v)
    catalog=pd.DataFrame(catalog,columns=['name','family','freq','scale']).set_index('name')
    return catalog,np.stack(list(targets.values()),axis=1)

def scheduled(dates,targets,freqs):
    out=np.full_like(targets,np.nan)
    for code,period in [('W','W-SUN'),('M','M'),('D','D'),('H',None)]:
        rows=np.array([0]) if period is None else np.flatnonzero(~dates.to_period(period).duplicated())
        idx=np.ix_(rows,np.flatnonzero(freqs==code))
        out[idx]=targets[idx]
        assert np.isfinite(out[idx]).all()
    return out
