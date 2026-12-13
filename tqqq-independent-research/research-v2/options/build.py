"""Build sorted official close series and discrepancy logs offline from frozen downloads."""
from pathlib import Path
import hashlib
import json
import pandas as pd

HERE = Path(__file__).resolve().parent
SYMBOLS = ['VXN', 'VIX', 'VIX3M']
START, END = '2009-01-01', '2026-11-30'


def build():
    columns, diffs, checks = {}, [], []
    for symbol in SYMBOLS:
        official = pd.read_csv(HERE / 'raw' / f'{symbol}_History.csv')
        official['DATE'] = pd.to_datetime(official.DATE, format='%m/%d/%Y')
        official = official.set_index('DATE')
        assert official.index.is_monotonic_increasing and official.index.is_unique
        data = official.loc[START:END]
        assert data.CLOSE.notna().all() and (data.CLOSE > 0).all()
        cols = data[['OPEN','HIGH','LOW','CLOSE']]
        ohlc_issue = (cols.min(axis=1) != cols.LOW) | (cols.max(axis=1) != cols.HIGH)
        columns[symbol] = data.CLOSE

        chart = json.loads((HERE / 'raw' / f'yahoo_{symbol}.json').read_bytes())['chart']['result'][0]
        assert chart['meta']['symbol'] == f'^{symbol}'
        timestamps = pd.to_datetime(chart['timestamp'], unit='s', utc=True)
        dates = pd.DatetimeIndex(timestamps.tz_convert(chart['meta']['exchangeTimezoneName']).date)
        second = pd.Series(chart['indicators']['quote'][0]['close'], index=dates).loc[START:END].dropna()
        assert second.index.is_unique
        paired = pd.concat([data.CLOSE.rename('cboe'), second.rename('yahoo')], axis=1).dropna()
        paired['delta'] = paired.cboe - paired.yahoo
        significant = paired[paired.delta.abs() > 0.01001].copy()
        significant['symbol'] = symbol
        diffs.append(significant)
        checks.append(dict(symbol=symbol, count=len(data), first=str(data.index[0].date()), last=str(data.index[-1].date()),
                           ohlc_inconsistency=int(ohlc_issue.sum()), yahoo_count=len(second), paired=len(paired),
                           matched_at_1cent=int((paired.delta.abs() <= .01001).sum()),
                           max_abs_difference=paired.delta.abs().max()))
    output = pd.DataFrame(columns).sort_index()
    output.index.name = 'Date'
    output.to_csv(HERE / 'options.csv',float_format='%.6f')
    missing = output.loc[output.isna().any(axis=1)]
    missing.to_csv(HERE / 'missing_on_union.csv',float_format='%.6f')
    pd.concat(diffs).rename_axis('Date').to_csv(HERE / 'discrepancies.csv', float_format='%.6f')
    pd.DataFrame(checks).to_csv(HERE / 'checks.csv',index=False)
    paths = sorted((HERE/'raw').glob('*'))
    (HERE/'raw.sha256').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  raw/{p.name}\n' for p in paths))


if __name__ == '__main__':
    build()
