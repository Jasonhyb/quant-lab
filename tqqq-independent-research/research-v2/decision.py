"""Check A invariance, predeclared formal gates and exploratory priority before reserved replay."""
import json
import pandas as pd
from pathlib import Path

root=Path('out/history')
def main():
    s=pd.read_csv(root/'summary.csv')
    old=pd.read_csv('prereg/summary.csv')
    pd.testing.assert_frame_equal(old,s[s.family!='B'].reset_index(drop=True),rtol=1e-10,atol=1e-12)
    pd.testing.assert_frame_equal(pd.read_csv('prereg/choices.csv'),pd.read_csv(root/'choices.csv'))
    family=pd.read_csv(root/'catalog.csv',index_col='name')
    assert sum(family.family=='B')==16
    b=s[s.scenario=='base'].set_index('name')
    h=s[s.scenario=='high'].set_index('name')
    intervals=pd.read_csv(root/'infer_paired.csv').query('block==63').set_index('pair')
    gates={}
    for control in ['sta40','vol40']:
        gates[control]=dict(lower_positive=bool(intervals.loc['dyn40-'+control,'fwer95_lower']>0),
            high_cost=bool(h.loc['dyn40','cagr']>h.loc[control,'cagr']),
            vol=bool(b.loc['dyn40','vol']<=1.1*b.loc[control,'vol']),
            es=bool(b.loc['dyn40','es']<=1.1*b.loc[control,'es']))
    strong=all(all(x.values()) for x in gates.values())
    score=s.pivot(index='name',columns='scenario',values='cagr')
    names=family.index[(family.scale==1)&(family.family!='S')]
    q=score.loc[names,['base','high','lag','open']].copy()
    q['worst_growth']=q.min(axis=1)
    q=q.join(b[['vol','dd','es','turn','family']])
    q['ok']=(q.vol<=.45)&(q.dd<=.55)&(q.es<=.07)&(q.turn<=8)
    q=q.sort_values(['ok','worst_growth','name'],ascending=[False,False,True])
    q.to_csv(root/'priority.csv')
    winner=q.index[0] if q.iloc[0].ok else None
    lock=dict(gates=gates,strong=strong,priority=winner)
    (root/'lock.json').write_text(json.dumps(lock,indent=2)+'\n')
    print(lock)
    print(q.head(10).round(4).to_string())
if __name__=='__main__':
    main()
