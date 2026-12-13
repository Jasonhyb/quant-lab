"""Structural and consistency checks on the frozen analysis, no new policies."""
from pathlib import Path
import numpy as np
import pandas as pd
from strategies import build,table
from run import select
from hashlib import sha256

def audit():
    prices=table('data/prices.csv')
    book=Path('out/history')
    data=pd.read_csv('data/sources.csv')
    for row in data.dropna(subset=['sha256']).itertuples():
        file=Path('data/raw')/row.name
        if not file.exists():
            file=Path('data')/row.name
        assert sha256(file.read_bytes()).hexdigest()==row.sha256,file
    for label in ['history','reserved']:
        folder=Path('out')/label
        result=pd.read_csv(folder/'summary.csv')
        assert not result.duplicated(['name','scenario']).any() and len(result)==205*7
        assert not result.isna().any().any()
        with np.load(folder/'base.npz') as db:
            np.testing.assert_allclose((1+db['ret']).prod(axis=0)*100000,
                    result.query('scenario=="base"').set_index('name').loc[db['names'],'wealth'])
            print(label,len(db['dates']),len(db['names']))
            panel=pd.DataFrame(db['ret'],index=pd.to_datetime(db['dates']),columns=db['names'])
            ((1+panel).resample('ME').prod()-1).to_csv(folder/'monthly.csv')
            window=prices.loc[panel.index]
            assert db['orders'].shape==(len(window),205,10)
            summary=result.query("scenario=='base'").set_index('name')
            efficient=pd.read_csv(folder/'frontier.csv').query("scenario=='base'").set_index('name')
            for risk in ['vol','dd','es']:
                for code,g in summary.iterrows():
                    if efficient.loc[code,risk+'_efficient']:
                        assert g.cagr>=summary.loc[summary[risk]<=g[risk],'cagr'].max()-1e-12
    cat,targets=build(prices,True)
    for marker in ['2014-02-18','2018-01-02','2020-03-16','2023-01-03','2026-01-02']:
        i=prices.index.get_loc(marker)
        prefix=prices.iloc[:i+1].copy()
        prefix.iloc[-1]*=np.linspace(.2,1.7,len(prices.columns))
        smaller,trunc=build(prefix,True)
        assert cat.equals(smaller)
        np.testing.assert_allclose(trunc[-1],targets[i],atol=1e-12)
    r=table(book/'training.csv.gz')
    t=table(book/'trades.csv.gz')
    rows=[]
    for year in range(2018,2027):
        earlier=r.index.year<year
        selected=select(r.loc[earlier],t.loc[earlier],cat,[year])
        expected=pd.read_csv(Path('out')/('history' if year<2026 else 'reserved')/'choices.csv')
        assert selected.chosen.tolist()==expected.loc[expected.year==year,'chosen'].tolist()
        rows.extend(selected.to_dict('records'))
    assert len(rows)==81
    print('Confirmed archived inputs, all cash-to-terminal returns, frontier inequalities, '
          'five timestamp perturbations x 196 policies, 81 truncated selections')
if __name__=='__main__':
    audit()
